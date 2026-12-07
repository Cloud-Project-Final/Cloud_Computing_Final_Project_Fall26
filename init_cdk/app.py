#!/usr/bin/env python3
import os

from aws_cdk import (
    App,
    Environment,
)
from components import Origin, Edge, PingCDN

REGIONS = {
    "virginia": "us-east-1",
    "cali": "us-west-1",
    "tokyo": "ap-northeast-1",
    "london": "eu-west-2",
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

# Lambda for simulating traffic from London
PingCDN(app, "PingFromLondon", "london-user", env=Environment(region=REGIONS["london"]))


app.synth()
