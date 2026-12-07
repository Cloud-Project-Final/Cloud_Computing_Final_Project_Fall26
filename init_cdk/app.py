#!/usr/bin/env python3
import os

from aws_cdk import (
    App,
    Environment,
)
from components import Origin, Node, NodeType, Edge, PingCDN

REGIONS = {"origin": "us-east-1", "edge1": "us-west-1", "edge2": "ap-northeast-1"}

app = App()
account = os.getenv("CDK_DEFAULT_ACCOUNT")

# Origin
origin = Origin(
    app,
    "Origin",
    env=Environment(account=account, region=REGIONS["origin"]),
)

# Edge
Edge.cls_init(origin.get_instance_ip())
Edge(
    app,
    "WestEdge",
    env=Environment(account=account, region=REGIONS["edge1"]),
)

Edge(
    app,
    "WestEdge",
    env=Environment(account=account, region=REGIONS["edge2"]),
)

PingCDN(
    app, "PingFromTokyo",
    env=Environment(
        region="ap-northeast-1" 
    )
)



app.synth()
