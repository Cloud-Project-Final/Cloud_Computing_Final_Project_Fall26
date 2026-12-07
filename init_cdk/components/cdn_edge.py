from aws_cdk import (
    Stack,
    Duration,
    aws_ec2 as ec2,
    CfnOutput,
    aws_iam as iam,
    aws_route53 as route53,
)
from constructs import Construct

# TODO: Check security group settings!!

Edge_NGINX_CONF = """
proxy_cache_path /var/cache/nginx/cdn levels=1:2 keys_zone=cdn_cache:10m max_size=1g inactive=60m use_temp_path=off;

map $http_x_purge_token $purge_cache {
    default 0;
    "wow-super-secret-key" 1;
}

server {
    listen 80;
    server_name www.pocketcdn.click _;

    location / {
        proxy_pass http://__ORIGIN__;
        proxy_cache cdn_cache;
        proxy_cache_valid 200 301 302 10m;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503;

        # Bypass old cache and overwrite with fresh origin response when token matches
        proxy_cache_bypass $purge_cache;

        add_header X-Cache-Status $upstream_cache_status always;
        add_header X-Edge-Node $hostname always;
        add_header X-Edge-Region "__EDGE_REGION__" always;
    }
}
"""

DOMAIN_NAME = "pocketcdn.click"

class Edge(Stack):
    cdn_origin_ip: str = ""

    @classmethod
    def cls_init(cls, origin_ip: str) -> None:
        cls.cdn_origin_ip = origin_ip
        
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        zones: list[str] | None = None,
        *,
        vpc: ec2.Vpc | None = None,
        sec_group: ec2.SecurityGroup | None = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        if not Edge.cdn_origin_ip:
            raise ValueError("Initialize Edge with the origin IP before creating an edge stack.")
        
        if not zones:
            zones = [self.availability_zones[0]]
        for zone in zones:
            if zone not in self.availability_zones:
                raise ValueError(f"{zone} is not a valid AZ within the selected region {self.region}")

        # VPC Setup
        if vpc is None:
            vpc = self._new_vpc(construct_id)

        # Security Group Setup
        if sec_group is None:
            sec_group = self._new_security_group(construct_id, vpc)

        role = iam.Role(
            self,
            f"{construct_id}_ROLE",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonSSMManagedInstanceCore"
                )
            ],
        )

        user_data: ec2.UserData = self._get_user_data()
        subnets = vpc.public_subnets
        hosted_zone = route53.HostedZone.from_lookup(
            self, f"{construct_id}_HZ", domain_name=DOMAIN_NAME
        )

        for zone in zones:
            # Select subnet
            subnet = ec2.SubnetSelection(
                subnets=subnets,
                availability_zones=[zone]
            )
            # EC2 Instance
            instance = ec2.Instance(
                self,
                f"{construct_id}_EC2_{zone[-1]}",
                vpc=vpc,
                vpc_subnets=subnet,
                security_group=sec_group,
                instance_type=ec2.InstanceType.of(
                    ec2.InstanceClass.T3, ec2.InstanceSize.MICRO
                ),
                machine_image=ec2.MachineImage.latest_amazon_linux2023(),
                role=role,
                user_data=user_data,
                user_data_causes_replacement=True,
            )
            # Output EC2 IP
            CfnOutput(
                self,
                f"{construct_id}_IP_OUT",
                value=instance.instance_public_ip,
            )
            # Create latency record
            route53.ARecord(
                self, 
                f"{construct_id}_RECORD_{zone[-1]}",
                zone=hosted_zone,
                record_name="www.pocketcdn.click",
                target=route53.RecordTarget.from_ip_addresses(instance.instance_public_ip),
                region=self.region,
                set_identifier=f"{self.region}-{zone[-1]}",
                ttl=Duration.seconds(300),
            )
                

    def _new_vpc(self, construct_id: str) -> ec2.Vpc:
        return ec2.Vpc(
            self,
            f"{construct_id}_VPC",
            max_azs=2,
            nat_gateways=0,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="public", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=24
                )
            ],
        )

    def _new_security_group(self, construct_id: str, vpc: ec2.Vpc) -> ec2.SecurityGroup:
        new_group = ec2.SecurityGroup(
            self,
            f"{construct_id}_SG",
            vpc=vpc,
            description="Allow SSH access",
            allow_all_outbound=True,
        )

        new_group.add_ingress_rule(
            ec2.Peer.any_ipv4(),
            ec2.Port.tcp(80),
            f"Allow HTTP",
        )

        return new_group

    def _get_user_data(self) -> ec2.UserData:
        user_data = ec2.UserData.for_linux()
        try:
            conf = Edge_NGINX_CONF.replace("__ORIGIN__", Edge.cdn_origin_ip)
            conf = conf.replace("__EDGE_REGION__", self.region)
            user_data.add_commands(
                "dnf install -y nginx",
                "mkdir -p /var/cache/nginx/cdn && chown nginx:nginx /var/cache/nginx/cdn",
                f"cat > /etc/nginx/conf.d/cdn.conf << 'EOF'\n{conf}\nEOF",
            )
        except (
            AttributeError
        ):  # In the case that edge stack is defined before origin
            raise AttributeError(
                "Likely did not create the origin stack before an edge."
            )
        
        user_data.add_commands("systemctl enable --now nginx")
        return user_data
