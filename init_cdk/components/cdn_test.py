from aws_cdk import (
    # Duration,
    Stack,
    aws_lambda as _lambda,
    # aws_apigateway as apigw
    # aws_sqs as sqs,
)
# import aws_cdk.aws_lambda_python_alpha as lambda_python
from constructs import Construct

class Test(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        fn = _lambda.Function(
            self,
            "TestCDN_CDK",
            runtime=_lambda.Runtime.PYTHON_3_15,
            handler="test_latency.lambda_handler",
            code=_lambda.Code.from_asset("lambda_handlers")
        )
        # fn = _lambdapython.PythonFunction(
        #     self,
        #     "TestCDN_CDK",
        #     entry="lambda_handlers",
        #     runtime=_lambda.Runtime.PYTHON_3_14,
        #     index="lambda_function.py",
        #     handler="lambda_handler",
        # )

        # endpoint = apigw.LambdaRestApi(
        #     self,
        #     "ApiGwEndpoint",
        #     handler=fn,
        #     rest_api_name="HelloApi"
        # )
