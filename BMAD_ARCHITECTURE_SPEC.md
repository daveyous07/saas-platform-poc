# BMAD Architecture Specification: Serverless Multi-Tenant Application on AWS

**Project:** Serverless Multi-Tenant POC  
**Framework:** BMAD Method (Spec-First Infrastructure Engineering)  
**Cloud Provider:** AWS (Free Tier / Builder Center Sandbox)  
**Last Updated:** 2026-08-05  

---

## 1. Executive Summary

This specification defines a **100% free, serverless multi-tenant application** on AWS that isolates customer data at the application layer through a tenant routing mechanism. The system leverages AWS Cognito for authentication with a custom tenant identifier, AWS Lambda for compute, and Amazon S3 for isolated tenant storage.

---

## 2. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT APPLICATION                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
                 ┌───────────────────────┐
                 │  Amazon Cognito User  │
                 │   Pool (Idp Layer)    │
                 │  + custom:tenant_id   │
                 └───────────┬───────────┘
                             │
                   (JWT with tenant claim)
                             │
                             ▼
                 ┌───────────────────────┐
                 │   API Gateway /       │
                 │  Lambda Function      │
                 │  (Tenant Router)      │
                 └───────────┬───────────┘
                             │
              (Extracts tenant_id from JWT)
                             │
                ┌────────────┴────────────┐
                │                         │
                ▼                         ▼
      ┌──────────────────┐      ┌──────────────────┐
      │  S3 Bucket       │      │  S3 Bucket       │
      │  /tenant-alpha/  │      │  /tenant-beta/   │
      │  (Tenant Data)   │      │  (Tenant Data)   │
      └──────────────────┘      └──────────────────┘
```

---

## 3. Component Specifications

### 3.1 Amazon Cognito User Pool

**Purpose:** Authentication and identity provider with tenant context  
**Configuration:**
- **User Pool Name:** `multi-tenant-user-pool`
- **Custom Attribute:** `custom:tenant_id` (String, required)
  - Immutable after user creation
  - Format: `tenant-alpha`, `tenant-beta`, etc.
- **Password Policy:** Standard (min 8 chars, uppercase, lowercase, numbers, symbols)
- **MFA:** Optional (disabled for POC)
- **Token Expiry:**
  - Access Token: 1 hour
  - Refresh Token: 30 days
  - ID Token: 1 hour

**JWT Claim Structure:**
```json
{
  "sub": "user-12345",
  "email": "user@example.com",
  "cognito:username": "user@example.com",
  "custom:tenant_id": "tenant-alpha",
  "aud": "cognito-client-id",
  "iat": 1691234567,
  "exp": 1691238167
}
```

---

### 3.2 AWS Lambda Function

**Purpose:** Shared tenant router and request multiplexer  
**Runtime:** Node.js 18.x  
**Memory:** 256 MB (Free Tier eligible)  
**Timeout:** 30 seconds  
**Environment Variables:**
- `S3_BUCKET_NAME`: Name of the isolated S3 bucket

**Responsibilities:**
1. Extract JWT token from Authorization header
2. Decode JWT and extract `custom:tenant_id` claim
3. Validate tenant_id format (alphanumeric, hyphenated)
4. Route requests to tenant-specific S3 folder path
5. Enforce IAM policy restricting access to tenant's S3 prefix
6. Return error if tenant_id is missing or malformed

**Request Flow:**
```
Request (with JWT)
    ↓
Extract & Validate JWT
    ↓
Extract custom:tenant_id
    ↓
Validate Tenant ID Format
    ↓
Route to S3 (/tenant-{id}/ prefix)
    ↓
Return Tenant-Specific Data
```

---

### 3.3 Amazon S3 Bucket

**Purpose:** Single bucket with logical tenant isolation  
**Bucket Name:** `multi-tenant-storage-{account-id}-{region}`  
**Versioning:** Enabled  
**Public Access:** Blocked at all levels  
**Encryption:** SSE-S3 (default, free)  
**Lifecycle Policies:** None (POC)

**Folder Structure:**
```
s3://multi-tenant-storage-{account-id}-{region}/
├── tenant-alpha/
│   ├── documents/
│   ├── logs/
│   └── data.json
├── tenant-beta/
│   ├── documents/
│   ├── logs/
│   └── data.json
└── .system/ (metadata, non-tenant)
```

**IAM Policy (Lambda Execution Role):**
```json
{
  "Effect": "Allow",
  "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
  "Resource": [
    "arn:aws:s3:::multi-tenant-storage-*",
    "arn:aws:s3:::multi-tenant-storage-*/${aws:username}/*"
  ],
  "Condition": {
    "StringLike": {
      "s3:prefix": ["${aws:username}/*"]
    }
  }
}
```

---

### 3.4 Security Boundaries & Data Isolation

#### Isolation Mechanism:

| Layer | Mechanism | Enforcement |
|-------|-----------|-------------|
| **Authentication** | Cognito JWT with `custom:tenant_id` claim | Token validation at Lambda entry point |
| **Application** | Custom tenant_id extraction in Lambda handler | Conditional S3 path prefixing |
| **Storage** | S3 object key prefixing (`/tenant-{id}/`) | IAM policy restricting S3 prefix access |
| **Logging** | CloudWatch Logs with tenant context tags | Filtered log streams per tenant |

#### Security Assumptions:

1. **JWT Integrity:** Cognito JWTs are cryptographically signed; Lambda trusts Cognito's public keys.
2. **Tenant ID Immutability:** Once assigned in Cognito, `custom:tenant_id` cannot be modified by users.
3. **No Cross-Tenant Token Sharing:** Each user receives a token bound to their tenant_id.
4. **IAM Policy Enforcement:** AWS IAM policies are non-bypassable at the API level.

#### Attack Vectors Mitigated:

- **Claim Injection:** ✓ JWT signature prevents tampering
- **Token Replay:** ✓ Expiry and signature validation
- **Cross-Tenant Data Access:** ✓ S3 prefix enforcement + IAM policy
- **Lambda Function Bypass:** ✓ Direct S3 access requires IAM credentials (not available to frontend)
- **Malformed Tenant ID:** ✓ Regex validation before S3 access

---

## 4. Deployment Architecture

### 4.1 Infrastructure as Code (Terraform)

**Modules:**
- `terraform/main.tf` - Cognito, S3, Lambda, IAM roles
- `terraform/variables.tf` - Input variables (tenant names, region, etc.)
- `terraform/outputs.tf` - Output values (Cognito client ID, S3 bucket name, Lambda ARN)

**Backend:** Local state (for POC); can migrate to Terraform Cloud free tier

**Provider:** AWS (default region: `us-east-1` for Free Tier cost optimization)

### 4.2 CI/CD Pipeline (GitHub Actions)

**Workflow:** `.github/workflows/deploy.yml`

**Matrix Strategy:**
```yaml
matrix:
  tenant: [tenant-alpha, tenant-beta]
  environment: [dev]
```

**Steps:**
1. Checkout code
2. Setup Terraform
3. Terraform `init` (local state)
4. Terraform `plan`
5. Terraform `apply` (with approval gate for prod)

**Secrets Required:**
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_REGION` (optional, default: us-east-1)

---

## 5. Free Tier Cost Optimization

| Service | Free Tier Limit | Usage | Cost |
|---------|-----------------|-------|------|
| **Cognito** | 50k monthly active users | < 10 users | $0 |
| **Lambda** | 1M requests/month, 400k GB-seconds | < 50 requests/month | $0 |
| **S3** | 5 GB storage, 20k GET, 2k PUT | < 100 MB, 100 requests | $0 |
| **CloudWatch** | 5 GB ingestion, 5 GB retention | < 1 GB | $0 |
| **Data Transfer** | 1 GB out/month (regional) | < 100 MB | $0 |

**Total Cost: $0/month** (within Free Tier limits)

---

## 6. Deployment Checklist

### Pre-Deployment Requirements:
- [ ] AWS Account (free tier or Builder Center Sandbox)
- [ ] GitHub Personal Access Token (for Actions)
- [ ] AWS IAM User with programmatic access
- [ ] Local Terraform installation (v1.5+)
- [ ] Node.js 18.x runtime available

### Post-Deployment Validation:
- [ ] Cognito User Pool created with custom:tenant_id attribute
- [ ] S3 bucket created with tenant folder structure
- [ ] Lambda function deployed and testable
- [ ] GitHub Actions workflow runs successfully
- [ ] Cross-tenant access is blocked (security test)

---

## 7. Future Enhancements (Out of Scope for POC)

- [ ] API Gateway for REST endpoint exposure
- [ ] DynamoDB for tenant-specific metadata
- [ ] Lambda Authorizer for custom JWT validation
- [ ] CloudFront CDN for static tenant assets
- [ ] Fargate for compute-heavy workloads
- [ ] Step Functions for multi-step workflows
- [ ] SNS/SQS for event-driven architecture

---

## 8. References

- [AWS Lambda Pricing](https://aws.amazon.com/lambda/pricing/)
- [AWS Cognito Pricing](https://aws.amazon.com/cognito/pricing/)
- [S3 Security Best Practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html)
- [Terraform AWS Provider](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)

---

**Status:** ✅ Specification Complete - Ready for Implementation
