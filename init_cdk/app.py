#!/usr/bin/env python3
import os

from aws_cdk import (
    App,
    Environment,
)
from components import Origin, Edge, PingCDN

REGIONS = {
    "virginia": "us-east-1",
    "ohio": "us-east-2",
    "cali": "us-west-1",
    "oregon": "us-west-2",
    "mumbai": "ap-south-1",
    "osaka": "ap-northeast-3",
    "seoul": "ap-northeast-2",
    "singapore": "ap-southeast-1",
    "sydney": "ap-southeast-2",
    "tokyo": "ap-northeast-1",
    "canada": "ca-central-1",
    "frankfurt": "eu-central-1",
    "ireland": "eu-west-1",
    "london": "eu-west-2",
    "paris": "eu-west-3",
    "stockholm": "eu-north-1",
    "saopaulo": "sa-east-1",
}

app = App()
account = os.getenv("CDK_DEFAULT_ACCOUNT")

# Origin
origin = Origin(
    app,
    "Origin",
    env=Environment(account=account, region=REGIONS["virginia"]),
)

# Setup origin IP for edges
Edge.cls_init(origin.get_instance_ip())

# US West Edge
Edge(
    app,
    "WestEdge",
    env=Environment(account=account, region=REGIONS["cali"]),
)

# US East Edge
Edge(
    app,
    "EastEdge",
    env=Environment(account=account, region=REGIONS["virginia"]),
)

# Japan Tokyo Edge
Edge(
    app,
    "JapanEdge",
    env=Environment(account=account, region=REGIONS["tokyo"]),
)

# Lambda for simulating traffic from Tokyo
PingCDN(app, "PingFromTokyo", "tokyo-user", env=Environment(region=REGIONS["tokyo"]))

# Change this string to desired demo region
# demo_region = "paris"

# # DEMO Edge
# Edge(
#     app,
#     f"DemoEdge",
#     env=Environment(account=account, region=REGIONS[demo_region]),
# )

# # DEMO Lambda
# PingCDN(
#     app,
#     f"DemoLambda",
#     f"{demo_region}-user",
#     env=Environment(region=REGIONS[demo_region]),
# )


app.synth()
