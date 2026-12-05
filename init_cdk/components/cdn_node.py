from aws_cdk import (
    Stack,
    Duration,
    aws_ec2 as ec2,
    CfnOutput,
    aws_iam as iam,
    aws_route53 as route53,
)
from constructs import Construct
from enum import Enum

# TODO: Check security group settings!!

ORIGIN_HTML = "<h1>Hello from the origin</h1>"

NODE_NGINX_CONF = """
proxy_cache_path /var/cache/nginx/cdn levels=1:2 keys_zone=cdn_cache:10m max_size=1g inactive=60m use_temp_path=off;
 
server {
    listen 80 default_server;
 
    location / {
        proxy_pass http://__ORIGIN__;
        proxy_cache cdn_cache;
        proxy_cache_valid 200 301 302 10m;
        proxy_cache_use_stale error timeout updating http_500 http_502 http_503;
        proxy_cache_bypass $http_secret_header;
        proxy_no_cache $http_secret_header;
        add_header X-Cache-Status $upstream_cache_status;
    }
}
"""

DOMAIN_NAME = "pocketcdn.click"


class NodeType(Enum):
    ORIGIN = 0
    EDGE = 1


class Node(Stack):
    cdn_origin_ip: str = ""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        type: NodeType,
        total_nodes: int = 1,
        zone: int | None = None,
        *,
        vpc: ec2.Vpc | None = None,
        sec_group: ec2.SecurityGroup | None = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        if (
            Node.cdn_origin_ip and type is NodeType.ORIGIN
        ):  # In the case a second origin is created
            raise AttributeError("CDN Origin is already defined.")

        # VPC Setup
        if vpc is None:
            vpc = self._new_vpc(construct_id)

        # Security Group Setup
        if sec_group is None:
            sec_group = self._new_security_group(construct_id, vpc)

        # Availability Zone
        availability_zone: str = ""
        if zone:
            try:
                availability_zone: str = self.availability_zones[zone]
            except IndexError:  # In case invalid zone index is given
                raise IndexError(
                    f"Invalid availability zone {zone} for region with zones {self.availability_zones}"
                )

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

        user_data: ec2.UserData = self._get_user_data(type)
        subnets = vpc.public_subnets
        hosted_zone = route53.HostedZone.from_lookup(
            self, f"{construct_id}_HZ", domain_name=DOMAIN_NAME
        )

        for i in range(total_nodes):
            if availability_zone:  # specific AZ
                subnet = ec2.SubnetSelection(
                    subnets=[subnets[i % len(subnets)]],
                    availability_zones=[availability_zone],
                )
            else:  # Default AZ
                subnet = ec2.SubnetSelection(
                    subnets=[subnets[i % len(subnets)]],
                )

            # EC2 Instance
            instance = ec2.Instance(
                self,
                f"{construct_id}_EC2_{i}",
                vpc=vpc,
                vpc_subnets=subnet,
                security_group=sec_group,
                instance_type=ec2.InstanceType.of(
                    ec2.InstanceClass.T3, ec2.InstanceSize.MICRO
                ),
                machine_image=ec2.MachineImage.latest_amazon_linux2023(),
                role=role,
                user_data=user_data,
            )
            # Output EC2 IP
            CfnOutput(
                self,
                "InstancePublicIp",
                value=instance.instance_public_ip,
            )
            # Set origin ip
            if type is NodeType.ORIGIN:
                Node.cdn_origin_ip = instance.instance_public_ip
            # Create latency record
            else:
                route53.ARecord(
                    self, 
                    f"{construct_id}_RECORD_{i}",
                    zone=hosted_zone,
                    record_name="www.pocketcdn.click",
                    target=route53.RecordTarget.from_ip_addresses(instance.instance_public_ip),
                    region=self.region,
                    set_identifier=f"ec2-{self.region}-{type.name}",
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

    def _get_user_data(self, type: NodeType) -> ec2.UserData:
        user_data = ec2.UserData.for_linux()
        if type == NodeType.EDGE:
            try:
                conf = NODE_NGINX_CONF.replace("__ORIGIN__", Node.cdn_origin_ip)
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
        else:
            user_data.add_commands(
                "dnf install -y nginx",
                f"echo '{ORIGIN_HTML}' > /usr/share/nginx/html/index.html",
            )
        user_data.add_commands("systemctl enable --now nginx")
        return user_data
