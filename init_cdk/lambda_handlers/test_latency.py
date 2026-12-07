import json
import logging
import requests

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    
    r = requests.get("http://www.pocketcdn.click")
    print("Status:", r.status_code)
    print("Cache status:", r.headers.get("X-Cache-Status"))
    print("Time elapsed:", r.elapsed)
         
    logger.info(f"CloudWatch logs group: {context.log_group_name}")
    
    return {
    "statusCode": r.status_code,
    "body": r.text
    }