from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as _lambda,
    aws_events as events,
    aws_events_targets as targets,
)
from constructs import Construct


class PingCDN(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        pinger_fn = _lambda.Function(
            self,
            "PingCDNFunction",
            function_name="ping-from-japan",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.lambda_handler",
            timeout=Duration.seconds(15),
            environment={"TARGET_URL": "http://www.pocketcdn.click/"},
            code=_lambda.Code.from_inline(
                "import urllib.request, os, time, json\n"
                "def lambda_handler(event, context):\n"
                "    start = time.perf_counter()\n"
                "    with urllib.request.urlopen(os.environ['TARGET_URL'], timeout=10) as r:\n"
                "        latency_ms = round((time.perf_counter() - start) * 1000, 2)\n"
                "        headers = {k.lower(): v for k, v in r.getheaders()}\n"
                "        cdn_info = {\n"
                "            'x-edge-region': headers.get('x-edge-region'),\n"
                "            'x-edge-node': headers.get('x-edge-node'),\n"
                "            'x-cache-status': headers.get('x-cache-status'),\n"
                "        }\n"
                "        # Filter out headers that weren't present\n"
                "        cdn_info = {k: v for k, v in cdn_info.items() if v is not None}\n"
                "        result = {'statusCode': r.getcode(), 'latencyMs': latency_ms, 'cdn': cdn_info}\n"
                "        print(json.dumps(result))\n"
                "        return result\n"
            ),
        )

        rule = events.Rule(
            self,
            "PingScheduleRule",
            schedule=events.Schedule.rate(Duration.minutes(5)),
        )
        rule.add_target(targets.LambdaFunction(pinger_fn))
