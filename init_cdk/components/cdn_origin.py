from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_iam as iam,
    aws_route53 as route53,
    aws_ec2 as ec2
)
from constructs import Construct

ORIGIN_HTML = "<h1>Hello from the origin</h1>"
DOMAIN_NAME = "pocketcdn.click"

class Origin(Stack):
    cdn_origin_ip: str = ""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        zone: str | None = None,
        vpc: ec2.Vpc | None = None,
        sec_group: ec2.SecurityGroup | None = None,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        if zone is None:
            zone = self.availability_zones[0]
        if zone not in self.availability_zones:
            raise ValueError(f"{zone} is not a valid AZ within the selected region {self.region}")
                
        if (Origin.cdn_origin_ip):  # In the case a second origin is created
            raise AttributeError("CDN Origin is already defined.")
        
        # VPC Setup
        if vpc is None:
            vpc = self._new_vpc(construct_id)

        # Security Group Setup
        if sec_group is None:
            sec_group = self._new_security_group(construct_id, vpc)
            
        # Role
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
        
        subnet = ec2.SubnetSelection(
            subnets=subnets,
            availability_zones=[zone]
        )
        # EC2 Instance
        instance = ec2.Instance(
            self,
            f"{construct_id}_EC2",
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
            f"{construct_id}_IP_OUT",
            value=instance.instance_public_ip,
        )
        Origin.cdn_origin_ip = instance.instance_public_ip

    def get_instance_ip(self) -> str:
        return Origin.cdn_origin_ip
        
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
        # TODO: implement security group for allowing traffic only from edge nodes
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
        user_data.add_commands(
            "dnf install -y nginx",
            f"echo '{ORIGIN_HTML}' > /usr/share/nginx/html/index.html",
        )
        user_data.add_commands("systemctl enable --now nginx")
        return user_data
