# Terraform Infrastructure as Code

This directory contains all AWS infrastructure definitions for the multi-tenant SaaS platform.

## Overview

The Terraform configuration follows a modular approach with separate modules for each AWS service:

```
terraform/
├── modules/
│   ├── iam/           # IAM roles and policies
│   ├── cognito/       # User authentication
│   ├── dynamodb/      # NoSQL database
│   ├── s3/            # Object storage
│   ├── rds/           # Relational database
│   └── cloudwatch/    # Logging and monitoring
├── main.tf            # Root module orchestration
├── variables.tf       # Input variables
├── outputs.tf         # Output values
└── terraform.tfvars.example  # Example values
```

## Prerequisites

1. **AWS Account** - Free tier or paid
2. **AWS CLI v2** - Configured with credentials
3. **Terraform v1.5+** - Install from terraform.io
4. **Git** - For version control

## Quick Start

### 1. Configure Variables

```bash
# Copy example to actual file
cp terraform.tfvars.example terraform.tfvars

# Edit with your values
vim terraform.tfvars
```

**Required variables:**
- `aws_region` - AWS region (default: us-east-1)
- `environment` - Environment name (dev, staging, production)
- `project_name` - Project identifier (default: saas-platform)
- `tenants` - List of store names (default: coffee-corner, tech-haven, pet-paradise)

**Optional variables:**
- OIDC provider credentials (Google, GitHub, Microsoft) - only if enabling social login
- GitHub repository - only if enabling GitHub Actions OIDC

### 2. Initialize Terraform

```bash
cd terraform
terraform init
```

This downloads AWS provider and initializes the state.

### 3. Review Plan

```bash
terraform plan
```

Shows what resources will be created. Review carefully!

**Expected resources:**
- 1 Cognito User Pool
- 1 Cognito App Client
- 5 DynamoDB tables
- 1 S3 bucket
- 1 RDS PostgreSQL instance
- IAM roles and policies
- CloudWatch log groups

### 4. Deploy Infrastructure

```bash
terraform apply
```

- Reviews plan again
- Asks for confirmation
- Creates AWS resources (~5-10 minutes)

### 5. View Outputs

```bash
terraform output

# Or specific output
terraform output cognito_user_pool_id
terraform output s3_bucket_name
```

**Important outputs:**
- `cognito_user_pool_id` - For user management
- `cognito_client_id` - For frontend login
- `dynamodb_*_table` - For Lambda access
- `s3_bucket_name` - For file storage
- `rds_endpoint` - For database connection

## Modules Explained

### IAM Module

Creates:
- **Lambda Execution Role** - Allows Lambda to access DynamoDB, S3, RDS, CloudWatch
- **GitHub Actions OIDC Role** - Allows GitHub Actions to deploy (if configured)

**Why separate roles?**
- Lambda needs specific AWS permissions
- GitHub Actions needs deployment permissions
- Different trust relationships

### Cognito Module

Creates:
- **User Pool** - Manages user authentication and storage
- **Custom Attributes:**
  - `custom:tenant_id` - Which store the user belongs to (immutable)
  - `custom:role` - TENANT_ADMIN, MANAGER, STAFF, CUSTOMER
  - `custom:store_name` - Human-readable store name

- **OIDC Providers** (optional):
  - Google OAuth
  - GitHub OAuth
  - Microsoft Entra ID

**Why Cognito?**
- AWS-native service
- Free tier: 50,000 monthly active users
- Handles JWT token generation
- Supports OIDC out of the box

### DynamoDB Module

Creates 5 tables for fast data access:

| Table | Primary Key | Use Case |
|-------|------------|----------|
| Products | tenant_id + product_id | Product catalog |
| Inventory | tenant_id + product_id | Stock levels |
| WebhookEvents | tenant_id + event_id | Event audit trail |
| TenantConfig | tenant_id | Store settings |
| FeatureFlags | tenant_id + flag_name | Per-tenant features |

**Why DynamoDB?**
- On-demand pricing (free tier)
- Single-digit millisecond latency
- Flexible schema (products have different attributes)
- Good for multi-tenant isolation (partition by tenant_id)

### S3 Module

Creates:
- Private bucket (no public access)
- Encryption enabled (SSE-S3 - free)
- Versioning enabled (accidental deletion recovery)
- Tenant folder structure: `tenants/{tenant-id}/`

**Why S3?**
- Built for file storage
- Free tier: 5 GB per month
- Automatic scaling
- Separation from database concerns

### RDS Module

Creates:
- PostgreSQL database (db.t3.micro - free tier)
- VPC and security group
- Encryption with KMS
- Automated backups

**Why RDS for relational data?**
- Orders need ACID transactions
- Customer records need referential integrity
- Complex queries (joins, aggregations)
- Audit logs need consistency

**Why NOT RDS for products/inventory?**
- DynamoDB is faster for these queries
- Simpler access patterns (get by tenant + product_id)
- No complex relationships needed

### CloudWatch Module

Creates:
- Log groups (7-day retention for free tier)
- Metric alarms for errors and performance
- Dashboard for monitoring

## AWS Cost Optimization

### Free Tier Services

```
Service          Free Tier           Cost with POC
─────────────────────────────────────────────────
Lambda           1M requests/month    ~50k requests  = $0
API Gateway      1M requests/month    ~50k requests  = $0
Cognito          50k MAU              ~10 users      = $0
DynamoDB         25 GB storage        ~100 MB        = $0
                 100 read units       ~10 units      = $0
                 25 write units       ~5 units       = $0
S3               5 GB storage         ~100 MB        = $0
                 20k GET/month        ~100           = $0
                 2k PUT/month         ~10            = $0
CloudWatch       5 GB logs/month      ~500 MB        = $0
RDS              750 hours/month      ~720 hours     = $0
                 20 GB storage        20 GB          = $0
─────────────────────────────────────────────────
TOTAL:                                             $0/month
```

### Monitoring Costs

Use AWS Billing Dashboard:
```
AWS Console → Billing → Bills → Current month
```

Set budget alerts:
```
AWS Console → Billing → Budgets → Create budget
Set threshold: $10/month
```

## Common Commands

```bash
# View current state
terraform state list

# Show specific resource
terraform state show aws_dynamodb_table.products

# Destroy all resources (CAREFUL!)
terraform destroy

# Target specific resource
terraform apply -target=module.dynamodb

# Refresh state without changes
terraform refresh

# Validate syntax
terraform validate

# Format code
terraform fmt -recursive
```

## Troubleshooting

### "Insufficient IAM permissions"
```
Error: Error creating DB subnet group: InvalidParameterValue: 
The DB subnet group does not contain a subnet in the Availability Zone of the DB instance
```
Solution: RDS needs subnets in multiple AZs. Module creates this automatically.

### "DynamoDB table already exists"
```
Error: error creating DynamoDB Table: ResourceInUseException: Table already exists
```
Solution: `terraform destroy` and re-apply, or import existing table.

### "S3 bucket name already exists"
```
Error: Error creating S3 bucket: BucketAlreadyExists: The requested bucket name is not available
```
Solution: Module uses random suffix to avoid name conflicts. If error persists, change project_name.

## Security Best Practices

### 1. Never Commit terraform.tfvars
```bash
# .gitignore contains this, but verify:
cat .gitignore | grep tfvars
```

### 2. Use Environment Variables for Secrets
```bash
export TF_VAR_google_oauth_client_secret="your-secret"
terraform apply
```

### 3. Enable State Locking (Production)
Use Terraform Cloud or S3 backend with DynamoDB lock table.

### 4. Review Every Plan
```bash
terraform plan
# Read output carefully before apply
```

## Next Steps

After infrastructure is created:

1. **Phase 4** - Create Lambda functions (backend API)
2. **Phase 5** - Create API Gateway endpoints
3. **Phase 6** - Configure GitHub Actions OIDC for deployments

## Cleanup

To remove all AWS resources:

```bash
cd terraform
terraform destroy

# Confirm when prompted
# Wait 5-10 minutes for resources to delete
```

**Verify cleanup:**
```bash
# Check if resources deleted
aws dynamodb list-tables
aws s3 ls
aws rds describe-db-instances
```

## Support

- Terraform Docs: https://registry.terraform.io/providers/hashicorp/aws/latest/docs
- AWS Free Tier: https://aws.amazon.com/free/
- Terraform Best Practices: https://www.terraform.io/language/style

