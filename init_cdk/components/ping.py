from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as _lambda,
)
from constructs import Construct

PING_CODE = """
import urllib.request, os, time, json

def lambda_handler(event, context):
    headers_to_send = {"User-Agent": "AWS-Lambda-Pinger"}
    
    # Pass {"purge": true} in the Lambda event payload to refresh the edge cache
    if isinstance(event, dict) and event.get("purge"):
        headers_to_send["X-Purge-Token"] = os.environ["PURGE_TOKEN"]

    req = urllib.request.Request(os.environ["TARGET_URL"], headers=headers_to_send)

    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=10) as r:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        resp_headers = {k.lower(): v for k, v in r.getheaders()}
        result = {
            "statusCode": r.getcode(),
            "latencyMs": latency_ms,
            "cdn": {
                "x-edge-region": resp_headers.get("x-edge-region"),
                "x-edge-node": resp_headers.get("x-edge-node"),
                "x-cache-status": resp_headers.get("x-cache-status"),
            },
        }
        print(json.dumps(result))
        return result
"""


class PingCDN(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        func_name: str,
        *,
        target_url: str = "http://www.pocketcdn.click",
        purge_token: str = "wow-super-secret-key",
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        ping = _lambda.Function(
            self,
            "PingCDNFunction",
            function_name=func_name,
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.lambda_handler",
            timeout=Duration.seconds(15),
            environment={
                "TARGET_URL": target_url,
                "PURGE_TOKEN": purge_token,
            },
            code=_lambda.Code.from_inline(PING_CODE),
        )
