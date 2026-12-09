# pocket-cdn

AWS infrastructure that allows users to setup and scale their own custom cdn to various regions.

## Description

<img width="500" height="202" alt="image" src="https://github.com/user-attachments/assets/2b84322b-0bac-4f15-b6c4-22e2af6edfc8" />

Pocket-cdn is an out-of-the-box collection of composable AWS CDK constructs for setting up a custom CDN. It allows
you to create a CDN for specified geographic regions and easily add regions later. The edge servers are EC2 instances 
configured to run nginx as a cache server and routing is done using Route53.

## Motivation
The motivation behind building pocket-cdn was to 
* learn how CDN services like AWS CloudFront and Cloudflare work under the hood.
* investigate how using a (custom) CDN would affect latency for users

## Getting Started

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd <repository-folder>
   ```

2. Create a domain and hosted zone in Route 53.

3. Make sure the AWS CLI is configured:
   ```bash
   aws configure
   ```

4. Update `DOMAIN_NAME` in the project code to match your Route 53 domain.

5. Bootstrap the AWS environment:
   ```bash
   cdk bootstrap
   ```

6. Deploy all stacks:
   ```bash
   cdk deploy --all
   ```


### Executing program

To test the latency of the CDN,
* navigate to Lambda under the AWS console
* Select the ping lambdas created to test the latency
* Click 'Test'

To test cache misses, in the input json enter
```
{
  purge: true
}
```

## Authors

* Quinlin
* Veeresh
* Anbu
* Rosy
