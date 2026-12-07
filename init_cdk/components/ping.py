from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as _lambda,
    aws_events as events,
    aws_events_targets as targets,
)
from constructs import Construct

class UrlPingerStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        pinger_fn = _lambda.Function(
            self, "UrlPingerFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="index.lambda_handler",
            timeout=Duration.seconds(15),
            environment={"TARGET_URL": "https://pocketcdn.click"},
            code=_lambda.Code.from_inline(
                "import urllib.request, os\n"
                "def lambda_handler(event, context):\n"
                "    with urllib.request.urlopen(os.environ['TARGET_URL'], timeout=10) as r:\n"
                "        return {'statusCode': r.getcode()}\n"
            ),
        )

        rule = events.Rule(
            self, "PingScheduleRule",
            schedule=events.Schedule.rate(Duration.minutes(5)),
        )
        rule.add_target(targets.LambdaFunction(pinger_fn))
