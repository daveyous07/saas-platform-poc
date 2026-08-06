# Serverless Multi-Tenant POC

[![CI/CD](https://github.com/daveyous07/saas-platform-poc/actions/workflows/deploy.yml/badge.svg)](https://github.com/daveyous07/saas-platform-poc/actions/workflows/deploy.yml)

A 100% free, serverless multi-tenant application on AWS using:
- **AWS Cognito** for authentication with tenant context
- **AWS Lambda** as a shared tenant router
- **Amazon S3** for isolated tenant storage
- **GitHub Actions** for CI/CD with multi-tenant matrix strategy
- **Terraform** for infrastructure as code

## Architecture

See `BMAD_ARCHITECTURE_SPEC.md` for detailed architecture specification, security boundaries, and isolation mechanisms.

## Project Structure

```
├── .github/workflows/
│   └── deploy.yml              # GitHub Actions CI/CD workflow with matrix strategy
├── terraform/
│   ├── main.tf                 # Cognito, S3, Lambda, IAM provisioning
│   ├── variables.tf            # Input variables
│   ├── outputs.tf              # Output values
│   └── lambda_function.zip     # Packaged Lambda function
├── lambda/
│   ├── index.js                # Node.js Lambda function (tenant router)
│   └── package.json            # Lambda dependencies
├── BMAD_ARCHITECTURE_SPEC.md   # Architecture specification
└── README.md                   # This file
```

## Quick Start

### Prerequisites

1. **AWS Account** - Free Tier or Builder Center Sandbox
2. **GitHub Account** - For storing secrets and running Actions
3. **Local Tools**:
   - Terraform v1.5+
   - AWS CLI v2
   - Node.js 18+ (optional, for local testing)
   - Git

### Setup Steps

1. **Configure AWS Credentials**
   ```bash
   # Create IAM User with programmatic access
   # Then configure locally:
   aws configure
   # Or set environment variables:
   export AWS_ACCESS_KEY_ID="your-key-id"
   export AWS_SECRET_ACCESS_KEY="your-secret-key"
   export AWS_REGION="us-east-1"
   ```

2. **Initialize Terraform**
   ```bash
   cd terraform
   terraform init
   ```

3. **Review Infrastructure Plan**
   ```bash
   terraform plan
   ```

4. **Deploy Infrastructure**
   ```bash
   terraform apply
   ```

5. **GitHub Actions Setup** (for CI/CD)
   - Go to repository Settings → Secrets → Actions
   - Add these secrets:
     - `AWS_ACCESS_KEY_ID`
     - `AWS_SECRET_ACCESS_KEY`
   - Push to `main` branch to trigger deployment

## Usage

### Create Tenant Users in Cognito

```bash
aws cognito-idp admin-create-user \
  --user-pool-id "<user-pool-id>" \
  --username "user@tenant-alpha.com" \
  --user-attributes \
    Name=email,Value=user@tenant-alpha.com \
    Name=custom:tenant_id,Value=tenant-alpha \
  --message-action SUPPRESS
```

### Invoke Lambda Function

```bash
# Get ID token from Cognito
TOKEN=$(aws cognito-idp admin-initiate-auth \
  --user-pool-id "<user-pool-id>" \
  --client-id "<client-id>" \
  --auth-flow ADMIN_NO_SRP_AUTH \
  --auth-parameters USERNAME=user@tenant-alpha.com,PASSWORD=TempPassword123! \
  --query 'AuthenticationResult.IdToken' \
  --output text)

# Invoke Lambda
aws lambda invoke \
  --function-name multi-tenant-poc-tenant-router \
  --payload "{\"headers\": {\"Authorization\": \"Bearer $TOKEN\"}, \"httpMethod\": \"GET\", \"path\": \"/data\"}" \
  response.json

cat response.json
```

## Security Features

- **JWT Validation**: Cognito-issued JWTs with cryptographic signatures
- **Tenant Isolation**: S3 prefix-based access control per tenant
- **IAM Enforcement**: Lambda execution role restricted to tenant-specific S3 paths
- **Immutable Tenant ID**: `custom:tenant_id` cannot be changed after user creation
- **Access Logging**: CloudWatch logs with tenant context

## Cost

**Total: $0/month** (within AWS Free Tier limits)

| Service | Limit | Usage |
|---------|-------|-------|
| Cognito | 50k MAU | <10 |
| Lambda | 1M requests/month | <50 |
| S3 | 5 GB storage | <100 MB |
| CloudWatch | 5 GB ingestion | <1 GB |
| Data Transfer | 1 GB out/month | <100 MB |

## Cleanup

To destroy all infrastructure and stop incurring costs:

```bash
cd terraform
terraform destroy
```

## Troubleshooting

### Lambda function not found
```bash
aws lambda list-functions --query 'Functions[*].[FunctionName, Runtime]' --output table
```

### Cognito User Pool issues
```bash
aws cognito-idp list-user-pools --max-results 10 --query 'UserPools[*].[Name, Id]' --output table
```

### S3 bucket not accessible
```bash
aws s3 ls multi-tenant-storage-*/
aws s3api head-bucket --bucket <bucket-name>
```

### GitHub Actions Failing
- Check AWS credentials in GitHub Secrets (Settings → Secrets → Actions)
- Verify IAM user has permissions: `s3:*`, `lambda:*`, `cognito-idp:*`
- Review Action logs in GitHub UI

## Next Steps

### For Production:
- [ ] Enable API Gateway for REST endpoint
- [ ] Implement JWT signature verification
- [ ] Add Lambda Authorizer for custom validation
- [ ] Use Terraform Cloud for remote state
- [ ] Add CloudFront CDN for static assets
- [ ] Implement multi-region failover
- [ ] Add DynamoDB for tenant metadata
- [ ] Enable VPC endpoints for private S3 access

## References

- [BMAD Architecture Specification](BMAD_ARCHITECTURE_SPEC.md)
- [AWS Lambda Best Practices](https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html)
- [Cognito Security](https://docs.aws.amazon.com/cognito/latest/developerguide/security.html)
- [S3 Security](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html)
- [Terraform AWS Provider](https://registry.terraform.io/providers/hashicorp/aws/latest/)
