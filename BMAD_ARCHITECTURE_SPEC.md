# BMAD Phase 2: Architecture Specification

**Project:** Multi-Tenant SaaS E-Commerce Platform  
**Date:** 2026-08-05  
**Status:** BMAD Phase 2 - Complete  
**Previous Phase:** ✅ BMAD_BUSINESS_REQUIREMENTS.md  

---

## 1. Architecture Overview

This document defines the **technical architecture** for the multi-tenant SaaS platform. It explains HOW the business requirements (from Phase 1) will be implemented using AWS services.

### Quick Reference: Spring Boot → AWS Mapping

| Spring Boot Concept | AWS Equivalent | Purpose |
|---|---|---|
| Spring Controller | API Gateway + Lambda | HTTP endpoint handling |
| Spring Service | Lambda Function | Business logic execution |
| Spring Security | Cognito + JWT + IAM | Authentication & authorization |
| JPA/Hibernate | SQLAlchemy + RDS | Relational data |
| Repository Pattern | DynamoDB Access Layer | Data persistence |
| @RequestBody validation | Pydantic | Input validation |
| @Transactional | RDS transactions | ACID guarantees |
| Spring Config Server | Secrets Manager | Secrets storage |
| Application Logs | CloudWatch Logs | Observability |
| Docker Container | Lambda Container Image | Deployment unit |

---

## 2. System Context Diagram

**What:** High-level view of entire system and external actors

```mermaid
graph TB
    USER["👤 Store Owner<br/>(Browser)"]
    EXTERNAL["🔗 External System<br/>(Shopify, POS, etc.)"]
    
    USER -->|HTTPS| SYSTEM["☁️ AWS Multi-Tenant<br/>SaaS Platform"]
    EXTERNAL -->|Webhooks| SYSTEM
    
    SYSTEM -->|Events| EXTERNAL
    
    subgraph AWS_CLOUD["AWS Cloud"]
        SYSTEM
    end
    
    style USER fill:#e1f5ff
    style EXTERNAL fill:#fff3e0
    style SYSTEM fill:#f3e5f5
    style AWS_CLOUD fill:#f5f5f5
```

**Explanation:**
- **Store Owner:** Uses web browser to manage store
- **AWS Platform:** Handles all business logic, data storage, integrations
- **External System:** Third-party service (POS, accounting, fulfillment)
- **Bidirectional:** Platform sends webhooks to external systems

---

## 3. Container Diagram

**What:** Internal components of the platform and how they interact

```mermaid
graph TB
    BROWSER["🌐 Browser<br/>Store Owner"]
    
    subgraph AWS_SERVICES["AWS Services"]
        COGNITO["🔐 Amazon Cognito<br/>User Pool<br/><br/>- Authentication<br/>- User Management<br/>- OIDC Integration"]
        
        APIGW["🚪 API Gateway<br/>HTTP Entry Point<br/><br/>- Route requests<br/>- Rate limiting<br/>- CORS"]
        
        LAMBDA_APP["⚡ Lambda Functions<br/>Business Logic<br/><br/>- Product Service<br/>- Order Service<br/>- Webhook Service"]
        
        DYNAMODB["📊 DynamoDB<br/>NoSQL Database<br/><br/>- Products<br/>- Inventory<br/>- Features<br/>- Events"]
        
        RDS["🗄️ RDS PostgreSQL<br/>Relational DB<br/><br/>- Orders<br/>- Customers<br/>- Payments<br/>- Audit Logs"]
        
        S3["🪣 Amazon S3<br/>Object Storage<br/><br/>- Product Images<br/>- Documents<br/>- Tenant Files"]
        
        SECRETS["🔑 Secrets Manager<br/>Secret Storage<br/><br/>- API Keys<br/>- DB Credentials<br/>- Signing Keys"]
        
        CLOUDWATCH["📊 CloudWatch<br/>Logging & Monitoring<br/><br/>- Logs<br/>- Metrics<br/>- Alarms"]
    end
    
    BROWSER -->|1. Login| COGNITO
    COGNITO -->|2. JWT Token| BROWSER
    BROWSER -->|3. API Request<br/>+ JWT| APIGW
    APIGW -->|4. Route to Lambda| LAMBDA_APP
    LAMBDA_APP -->|5. Validate JWT| COGNITO
    LAMBDA_APP -->|6. Query Data| DYNAMODB
    LAMBDA_APP -->|7. Query Data| RDS
    LAMBDA_APP -->|8. Store/Fetch Files| S3
    LAMBDA_APP -->|9. Fetch Secrets| SECRETS
    LAMBDA_APP -->|10. Publish Logs| CLOUDWATCH
    LAMBDA_APP -->|11. Response| APIGW
    APIGW -->|12. JSON Response| BROWSER
    
    style BROWSER fill:#e1f5ff
    style AWS_SERVICES fill:#f5f5f5
    style COGNITO fill:#c8e6c9
    style APIGW fill:#bbdefb
    style LAMBDA_APP fill:#ffe0b2
    style DYNAMODB fill:#f8bbd0
    style RDS fill:#f8bbd0
    style S3 fill:#e0e0e0
    style SECRETS fill:#e1bee7
    style CLOUDWATCH fill:#fff9c4
```

**Flow Explanation:**

1. **Authentication:** User logs in via Cognito (OIDC or password)
2. **Token:** Cognito issues JWT token containing tenant_id, role, email
3. **API Call:** Browser sends API request with JWT in Authorization header
4. **Routing:** API Gateway routes to appropriate Lambda function
5. **Validation:** Lambda validates JWT signature against Cognito
6. **Business Logic:** Lambda processes request (product CRUD, order creation, etc.)
7. **Database:** Lambda queries DynamoDB (fast, schemaless) or RDS (relational)
8. **Storage:** Lambda retrieves/stores files in S3
9. **Secrets:** Lambda fetches API keys, database credentials from Secrets Manager
10. **Logging:** Lambda writes structured logs to CloudWatch
11. **Response:** Lambda returns JSON response
12. **Display:** Browser displays data to user

---

## 4. Deployment Diagram

**What:** How infrastructure is created and deployed

```mermaid
graph LR
    DEV["👨‍💻 Developer<br/>Laptop"]
    
    GIT["📦 GitHub Repository<br/>- Source Code<br/>- Infrastructure<br/>- Tests"]
    
    GHACTIONS["🤖 GitHub Actions<br/>CI/CD Pipeline<br/>- Test<br/>- Build<br/>- Deploy"]
    
    OIDC["🔐 GitHub OIDC<br/>Token Exchange<br/>- No Static Keys<br/>- Temp Credentials"]
    
    IAM["👮 AWS IAM<br/>Deployment Role<br/>- Terraform Permissions<br/>- Lambda Deployment"]
    
    TERRAFORM["🏗️ Terraform<br/>Infrastructure<br/>as Code<br/>- Plan Changes<br/>- Apply Changes"]
    
    AWS_INFRA["☁️ AWS<br/>Resources<br/>- Lambda<br/>- DynamoDB<br/>- RDS<br/>- Cognito"]
    
    DEV -->|git push| GIT
    GIT -->|Webhook| GHACTIONS
    GHACTIONS -->|Request Token| OIDC
    OIDC -->|Assume Role| IAM
    IAM -->|Credentials| TERRAFORM
    TERRAFORM -->|Create/Update| AWS_INFRA
    
    style DEV fill:#e1f5ff
    style GIT fill:#c8e6c9
    style GHACTIONS fill:#ffe0b2
    style OIDC fill:#e1bee7
    style IAM fill:#ffccbc
    style TERRAFORM fill:#f8bbd0
    style AWS_INFRA fill:#b3e5fc
```

**Security Principle:**
- No AWS access keys hardcoded
- GitHub Actions → OIDC → IAM role → Temporary credentials
- Credentials auto-expire after 1 hour
- Every deployment is auditable

---

## 5. Tenant Isolation Architecture

**What:** How we ensure Coffee Corner cannot access Tech Haven's data

### 5.1 Authentication Layer Isolation

**Cognito User Pool Structure:**

```
Cognito User Pool: multi-tenant-saaS-pool

├── Coffee Corner Users
│   ├── admin@coffee.com
│   │   └── custom:tenant_id = "coffee-corner"
│   ├── manager@coffee.com
│   │   └── custom:tenant_id = "coffee-corner"
│   └── staff@coffee.com
│       └── custom:tenant_id = "coffee-corner"
│
├── Tech Haven Users
│   ├── admin@tech.com
│   │   └── custom:tenant_id = "tech-haven"
│   └── staff@tech.com
│       └── custom:tenant_id = "tech-haven"
│
└── Pet Paradise Users
    └── admin@pet.com
        └── custom:tenant_id = "pet-paradise"
```

**Why:** Cognito never issues a JWT with wrong tenant_id. Immutable after user creation.

### 5.2 Application Layer Isolation

**Every API Request Flow:**

```mermaid
graph TD
    REQUEST["API Request<br/>POST /products<br/>Authorization: Bearer JWT"]
    
    VALIDATION["Extract & Validate JWT<br/>(Middleware)"]
    
    JWT_CHECK{"JWT Valid<br/>& Not Expired?"}
    
    EXTRACT["Extract Claims:<br/>- sub (user ID)<br/>- tenant_id<br/>- role<br/>- email"]
    
    REQUEST_TENANT{"Request includes<br/>tenant_id?"}
    
    COMPARE{"Extracted tenant_id<br/>==<br/>Request tenant_id?"}
    
    ALLOWED["✅ Attach tenant context<br/>to request"]
    
    DENIED["❌ Return 403 Forbidden<br/>Log security event"]
    
    REQUEST --> VALIDATION
    VALIDATION --> JWT_CHECK
    JWT_CHECK -->|No| DENIED
    JWT_CHECK -->|Yes| EXTRACT
    EXTRACT --> REQUEST_TENANT
    REQUEST_TENANT -->|No| DENIED
    REQUEST_TENANT -->|Yes| COMPARE
    COMPARE -->|Match| ALLOWED
    COMPARE -->|Mismatch| DENIED
    
    style REQUEST fill:#e1f5ff
    style ALLOWED fill:#c8e6c9
    style DENIED fill:#ffcdd2
```

**Example:**

```
Coffee Corner Admin tries:
POST /products?tenant_id=tech-haven

JWT contains:
{
  "sub": "admin-coffee-001",
  "email": "admin@coffee.com",
  "tenant_id": "coffee-corner"
}

Request says: tech-haven
JWT says: coffee-corner
Mismatch → DENIED ✅ (Good)
```

### 5.3 Database Layer Isolation

**DynamoDB Query Pattern:**

```python
# Wrong (No Tenant Filter)
response = dynamodb.query(
    TableName='Products',
    KeyConditionExpression='product_id = :id',
    ExpressionAttributeValues={':id': 'prod-123'}
)
# Returns: ALL products with id=prod-123 from ALL tenants ❌ UNSAFE

# Correct (With Tenant Filter)
response = dynamodb.query(
    TableName='Products',
    KeyConditionExpression='tenant_id = :tid AND product_id = :id',
    ExpressionAttributeValues={
        ':tid': 'coffee-corner',  # From JWT
        ':id': 'prod-123'
    }
)
# Returns: Only coffee-corner product with id=prod-123 ✅ SAFE
```

**RDS Query Pattern:**

```sql
-- Wrong (No Tenant Filter)
SELECT * FROM products WHERE product_id = 'prod-123';
-- Returns all products from all tenants ❌

-- Correct (With Tenant Filter)
SELECT * FROM products 
WHERE tenant_id = 'coffee-corner' 
  AND product_id = 'prod-123';
-- Returns only coffee-corner's product ✅
```

### 5.4 Storage Layer Isolation

**S3 Bucket Structure:**

```
s3://saas-platform-storage/

├── tenants/
│   ├── coffee-corner/
│   │   ├── images/
│   │   │   ├── latte.jpg
│   │   │   └── espresso.jpg
│   │   └── documents/
│   │       └── menu-2024.pdf
│   │
│   ├── tech-haven/
│   │   ├── images/
│   │   │   ├── laptop.jpg
│   │   │   └── phone.jpg
│   │   └── documents/
│   │       └── catalog.pdf
│   │
│   └── pet-paradise/
│       ├── images/
│       └── documents/
```

**IAM Policy (Lambda Execution Role):**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::saas-platform-storage/tenants/*",
      "Condition": {
        "StringEquals": {
          "s3:x-amz-acl": "private"
        }
      }
    }
  ]
}
```

**Lambda Code:**

```python
def get_product_image(tenant_id: str, product_id: str):
    # Construct S3 key using tenant context
    s3_key = f"tenants/{tenant_id}/images/{product_id}.jpg"
    
    # Lambda can only access tenant's folder
    response = s3_client.get_object(
        Bucket='saas-platform-storage',
        Key=s3_key  # Path includes tenant_id
    )
    return response['Body'].read()
```

**Why It Works:**
- Coffee Corner admin can only upload to `/tenants/coffee-corner/`
- S3 path includes tenant_id
- IAM policy allows access to `tenants/*` path
- In practice, Lambda code enforces tenant from JWT

### 5.5 Authorization Layer Isolation

**Role-Based Access Control:**

```mermaid
graph TD
    REQUEST["Request to<br/>PUT /products/{id}<br/>Delete product"]
    
    TENANT_CHECK["Tenant Match?<br/>JWT tenant_id<br/>== URL tenant_id"]
    
    ROLE_CHECK["Role Check:<br/>User Role?"]
    
    ADMIN_TENANT["TENANT_ADMIN?"]
    MANAGER["MANAGER?"]
    STAFF["STAFF?"]
    CUSTOMER["CUSTOMER?"]
    
    ALLOWED["✅ Allowed<br/>Delete product"]
    DENIED["❌ Denied<br/>Insufficient permissions"]
    
    REQUEST --> TENANT_CHECK
    TENANT_CHECK -->|No| DENIED
    TENANT_CHECK -->|Yes| ROLE_CHECK
    ROLE_CHECK --> ADMIN_TENANT
    ADMIN_TENANT -->|Yes| ALLOWED
    ADMIN_TENANT -->|No| MANAGER
    MANAGER -->|Yes| ALLOWED
    MANAGER -->|No| STAFF
    STAFF -->|Yes| ALLOWED
    STAFF -->|No| CUSTOMER
    CUSTOMER -->|Yes| DENIED
    CUSTOMER -->|No| DENIED
    
    style REQUEST fill:#e1f5ff
    style ALLOWED fill:#c8e6c9
    style DENIED fill:#ffcdd2
```

**Permission Matrix:**

| Action | TENANT_ADMIN | MANAGER | STAFF | CUSTOMER |
|--------|---|---|---|---|
| Create Product | ✅ | ❌ | ❌ | ❌ |
| Update Product | ✅ | ✅ | ❌ | ❌ |
| Delete Product | ✅ | ❌ | ❌ | ❌ |
| Create Order | ❌ | ✅ | ✅ | ✅ |
| Update Inventory | ❌ | ✅ | ✅ | ❌ |
| View Reports | ✅ | ✅ | ❌ | ❌ |
| Manage Users | ✅ | ❌ | ❌ | ❌ |

---

## 6. Authentication Flow

**What:** How users log in and get access tokens

### 6.1 Password Authentication Flow

```mermaid
sequenceDiagram
    participant Browser
    participant Cognito
    participant Lambda
    participant DynamoDB
    
    Browser->>Cognito: POST /oauth2/token<br/>username=admin@coffee.com<br/>password=****
    
    Cognito->>Cognito: Validate credentials<br/>Hash password<br/>Check MFA if enabled
    
    Note over Cognito: Create JWT payload:<br/>{<br/>  "sub":"12345",<br/>  "email":"admin@coffee.com",<br/>  "tenant_id":"coffee-corner",<br/>  "role":"TENANT_ADMIN"<br/>}
    
    Cognito->>Cognito: Sign JWT with<br/>Cognito Private Key
    
    Cognito-->>Browser: 200 OK<br/>access_token=eyJhbGc...<br/>id_token=eyJhbGc...<br/>refresh_token=...
    
    Note over Browser: Store JWT in<br/>localStorage or sessionStorage
    
    Browser->>Lambda: GET /products<br/>Authorization: Bearer eyJhbGc...
    
    Lambda->>Lambda: Extract JWT<br/>from Authorization header
    
    Lambda->>Lambda: Get Cognito Public Key<br/>(from JWKS endpoint)
    
    Lambda->>Lambda: Verify JWT signature<br/>Validate issuer<br/>Validate expiration<br/>Validate claims
    
    Lambda->>Lambda: Extract tenant_id<br/>from JWT claims
    
    Lambda->>DynamoDB: Query products<br/>WHERE tenant_id='coffee-corner'
    
    DynamoDB-->>Lambda: Return products
    
    Lambda-->>Browser: 200 OK<br/>[products...]
```

**Key Security Points:**
- ✅ Passwords never sent to client
- ✅ JWT signed by Cognito private key
- ✅ Client cannot forge JWT
- ✅ Backend validates signature (not just decode)
- ✅ tenant_id immutable in JWT

### 6.2 JWT Structure

**Example JWT Payload:**

```json
{
  "sub": "user-12345",
  "email": "admin@coffee.com",
  "email_verified": true,
  "cognito:username": "admin@coffee.com",
  "custom:tenant_id": "coffee-corner",
  "custom:role": "TENANT_ADMIN",
  "aud": "cognito-client-id-12345",
  "event_id": "event-12345",
  "token_use": "id",
  "auth_time": 1691234567,
  "exp": 1691238167,
  "iat": 1691234567,
  "iss": "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_abcd1234"
}
```

**Claims Explanation:**

| Claim | Meaning | Used For |
|-------|---------|----------|
| `sub` | Subject (user ID) | Identify user uniquely |
| `email` | User email | Display, notifications |
| `custom:tenant_id` | Store identifier | Enforce tenant isolation |
| `custom:role` | User role | Authorization (TENANT_ADMIN, MANAGER, etc.) |
| `aud` | Audience (app ID) | Verify token is for this app |
| `exp` | Expiration time | Token lifetime (default 1 hour) |
| `iat` | Issued at time | Token issue time |
| `iss` | Issuer | Verify signed by Cognito |

---

## 7. OIDC Authentication Flow

**What:** How users log in via external providers (Google, GitHub, Microsoft)

### 7.1 OIDC Architecture

```mermaid
graph LR
    Browser["🌐 Browser<br/>User"]
    
    Cognito["🔐 Cognito<br/>Identity Broker"]
    
    Google["Google<br/>OAuth Server"]
    GitHub["GitHub<br/>OAuth Server"]
    Microsoft["Microsoft<br/>OAuth Server"]
    
    Lambda["⚡ Lambda<br/>Application"]
    
    Browser -->|1. Click 'Login with Google'| Cognito
    Cognito -->|2. Redirect to Google| Google
    Google -->|3. Show Login Screen| Browser
    Browser -->|4. Enter Credentials| Google
    Google -->|5. Grant Permission?| Browser
    Browser -->|6. Approve| Google
    Google -->|7. Authorization Code| Cognito
    Cognito -->|8. Token Exchange| Google
    Google -->|9. Google JWT| Cognito
    Cognito -->|10. Create/Link User<br/>Issue JWT| Browser
    Browser -->|11. Call API with JWT| Lambda
    Lambda -->|12. Validate JWT| Cognito
    Lambda -->|Serve Content| Browser
    
    style Browser fill:#e1f5ff
    style Cognito fill:#c8e6c9
    style Google fill:#fff9c4
    style GitHub fill:#e0e0e0
    style Microsoft fill:#b3e5fc
    style Lambda fill:#ffe0b2
```

### 7.2 OIDC Sequence Diagram

```mermaid
sequenceDiagram
    participant User
    participant Browser
    participant Cognito
    participant Google
    
    User->>Browser: Click "Login with Google"
    Browser->>Cognito: GET /oauth2/authorize?<br/>response_type=code<br/>client_id=***<br/>redirect_uri=***
    
    Cognito->>Google: Redirect to Google<br/>Authorization Endpoint
    
    Google->>Browser: Show login screen
    User->>Browser: Enter email & password
    Browser->>Google: POST credentials
    
    Google->>Browser: "Grant permissions?"
    User->>Browser: Click "Allow"
    Browser->>Google: Grant permission
    
    Google->>Cognito: 302 Redirect with<br/>authorization_code=abc123
    
    Cognito->>Google: POST /token<br/>code=abc123<br/>client_id=***<br/>client_secret=***
    
    Google-->>Cognito: 200 OK<br/>access_token=...<br/>id_token=... (Google JWT)
    
    Cognito->>Cognito: Validate Google JWT<br/>Extract user info:<br/>- email<br/>- name<br/>- picture
    
    Cognito->>Cognito: Check if user exists<br/>in Cognito
    
    alt User exists
        Cognito->>Cognito: Update user attributes
    else User doesn't exist
        Cognito->>Cognito: Create new user<br/>Set custom:tenant_id<br/>Set custom:role
    end
    
    Cognito->>Cognito: Create Cognito JWT<br/>with tenant_id claim
    
    Cognito-->>Browser: 302 Redirect with<br/>code=xyz789
    
    Browser->>Cognito: POST /oauth2/token<br/>code=xyz789
    
    Cognito-->>Browser: 200 OK<br/>access_token=...<br/>id_token=... (Cognito JWT)<br/>refresh_token=...
    
    Browser->>Browser: Extract tenant_id<br/>from id_token
    
    Note over Browser: Now user logged in<br/>as Coffee Corner Admin
```

### 7.3 OIDC Configuration in Cognito

**Cognito User Pool OIDC Settings:**

```hcl
# terraform/modules/cognito/main.tf

resource "aws_cognito_identity_provider" "google" {
  user_pool_id  = aws_cognito_user_pool.main.id
  provider_name = "Google"
  provider_type = "Google"

  provider_details = {
    client_id     = var.google_client_id
    client_secret = var.google_client_secret
    authorize_scopes = "email openid profile"
  }

  attribute_mapping = {
    email       = "email"
    name        = "name"
    picture     = "picture"
    given_name  = "given_name"
    family_name = "family_name"
  }
}

resource "aws_cognito_user_pool_client" "app" {
  user_pool_id = aws_cognito_user_pool.main.id
  
  # Enable OIDC flows
  allowed_oauth_flows = [
    "code",          # Authorization Code flow
    "implicit"       # Implicit flow (less secure)
  ]

  # Allow these providers
  allowed_oauth_flows_user_pool_client = true
  
  allowed_oauth_scopes = [
    "email",
    "openid",
    "profile"
  ]

  # Where to redirect after login
  callback_urls = [
    "https://yourdomain.com/callback",
    "http://localhost:3000/callback"
  ]

  # Allowed logout URLs
  logout_urls = [
    "https://yourdomain.com/logout",
    "http://localhost:3000/logout"
  ]

  explicit_auth_flows = [
    "ALLOW_USER_PASSWORD_AUTH",     # Direct username/password login
    "ALLOW_REFRESH_TOKEN_AUTH",     # Token refresh
    "ALLOW_USER_SRP_AUTH"           # SRP (Secure Remote Password)
  ]
}
```

### 7.4 OIDC Benefits

| Benefit | Why It Matters |
|---------|---|
| **No Password Storage** | User's password only known by Google/GitHub/Microsoft |
| **Stronger Security** | External providers enforce MFA, 2FA |
| **Better UX** | Users don't remember another password |
| **Social Login** | "Login with Google" is familiar |
| **Compliance** | No password database to breach |
| **User Data** | Automatically get profile info from provider |

---

## 8. Webhook Architecture

**What:** How external systems get notified when events occur

### 8.1 Webhook Flow

```mermaid
graph TB
    ORDER_API["Order API<br/>Lambda"]
    
    ORDER_CREATED["Order Created<br/>Event<br/><br/>order_id: ord-001<br/>tenant_id: coffee-corner<br/>items: [...]<br/>customer: {...}"]
    
    WEBHOOK_DDB["Webhook Events<br/>DynamoDB<br/><br/>Store event<br/>for audit trail"]
    
    WEBHOOK_LAMBDA["Webhook Dispatcher<br/>Lambda<br/><br/>- Fetch webhook URL<br/>- Create HMAC signature<br/>- POST to URL<br/>- Track response"]
    
    TENANT_CONFIG["Tenant Config<br/>DynamoDB<br/><br/>webhook_url:<br/>https://coffee.com/webhooks"]
    
    EXTERNAL_SYS["External System<br/>Coffee Corner POS<br/><br/>POST /webhooks/order-created<br/>Body:<br/>{...order data...}<br/>Header:<br/>X-Signature: sha256=..."]
    
    RETRY_LAMBDA["Retry Worker<br/>Lambda<br/><br/>Poll failed webhooks<br/>Exponential backoff<br/>Max retries: 5"]
    
    ORDER_API -->|1. Create Order| ORDER_CREATED
    ORDER_API -->|2. Publish Event| WEBHOOK_DDB
    ORDER_API -->|3. Trigger| WEBHOOK_LAMBDA
    WEBHOOK_LAMBDA -->|4. Load Config| TENANT_CONFIG
    WEBHOOK_LAMBDA -->|5. GET URL| TENANT_CONFIG
    WEBHOOK_LAMBDA -->|6. POST Event| EXTERNAL_SYS
    WEBHOOK_LAMBDA -->|7. Log Status| WEBHOOK_DDB
    
    WEBHOOK_DDB -->|8. Scheduled Check| RETRY_LAMBDA
    RETRY_LAMBDA -->|9. Retry Failed| WEBHOOK_LAMBDA
    
    style ORDER_API fill:#ffe0b2
    style WEBHOOK_LAMBDA fill:#ffccbc
    style RETRY_LAMBDA fill:#ffccbc
    style WEBHOOK_DDB fill:#f8bbd0
    style TENANT_CONFIG fill:#f8bbd0
    style EXTERNAL_SYS fill:#e0e0e0
```

### 8.2 Webhook Payload Structure

**Order Created Webhook Payload:**

```json
{
  "event_id": "evt-001",
  "event_type": "order.created",
  "timestamp": "2026-08-05T12:34:56Z",
  "tenant_id": "coffee-corner",
  "store_id": "coffee-corner-main",
  "data": {
    "order": {
      "order_id": "ord-001",
      "customer": {
        "customer_id": "cust-001",
        "name": "John Doe",
        "email": "john@example.com"
      },
      "items": [
        {
          "product_id": "prod-001",
          "product_name": "Latte",
          "quantity": 2,
          "price": 5.50
        }
      ],
      "total": 11.00,
      "status": "PENDING",
      "created_at": "2026-08-05T12:34:56Z"
    }
  },
  "metadata": {
    "delivery_attempt": 1,
    "retry_count": 0
  }
}
```

**Headers:**

```
Content-Type: application/json
X-Event-ID: evt-001
X-Event-Type: order.created
X-Timestamp: 2026-08-05T12:34:56Z
X-Signature: sha256=<HMAC signature>
```

### 8.3 HMAC Signature Generation

**Server Side (AWS Lambda):**

```python
import hmac
import hashlib
import json

def generate_webhook_signature(payload: dict, secret_key: str) -> str:
    """Generate HMAC-SHA256 signature for webhook payload"""
    
    # Serialize payload to JSON (deterministic order)
    payload_json = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    
    # Create HMAC-SHA256 signature
    signature = hmac.new(
        secret_key.encode(),
        payload_json.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return f"sha256={signature}"

# When sending webhook:
webhook_payload = {
    "event_type": "order.created",
    "order_id": "ord-001",
    "timestamp": "2026-08-05T12:34:56Z"
}

secret_key = "webhook-secret-key-from-tenant-config"
signature = generate_webhook_signature(webhook_payload, secret_key)

# POST to external system
headers = {
    "X-Signature": signature,
    "Content-Type": "application/json"
}
```

**Client Side (External System - POS):**

```python
# When receiving webhook, verify signature

import hmac
import hashlib
import json

def verify_webhook_signature(payload: bytes, header_signature: str, secret_key: str) -> bool:
    """Verify webhook signature"""
    
    # Compute expected signature
    expected_sig = hmac.new(
        secret_key.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    # Compare signatures (constant-time comparison to prevent timing attacks)
    return hmac.compare_digest(
        header_signature.replace("sha256=", ""),
        expected_sig
    )

# In webhook receiver:
@app.post("/webhooks/order-created")
async def handle_webhook(request: Request):
    # Get raw body
    body = await request.body()
    
    # Get signature from header
    signature = request.headers.get("X-Signature")
    
    # Get secret from environment (stored securely, not in code)
    secret = os.getenv("SAAS_WEBHOOK_SECRET")
    
    # Verify signature
    if not verify_webhook_signature(body, signature, secret):
        return JSONResponse(
            {"error": "Invalid signature"},
            status_code=401
        )
    
    # Signature valid, process webhook
    payload = json.loads(body)
    # ... process order ...
    
    return {"success": True}
```

### 8.4 Retry Logic

**Retry Strategy:**

```python
# Exponential backoff retry logic

RETRY_ATTEMPTS = 5
RETRY_DELAYS = [
    60,      # 1st retry: 1 minute after failure
    300,     # 2nd retry: 5 minutes after 1st
    1800,    # 3rd retry: 30 minutes after 2nd
    3600,    # 4th retry: 1 hour after 3rd
    7200     # 5th retry: 2 hours after 4th
]

def schedule_webhook_retry(event_id: str, attempt_number: int):
    """Schedule retry with exponential backoff"""
    
    if attempt_number >= RETRY_ATTEMPTS:
        # Max retries exceeded, mark as failed
        update_webhook_event(event_id, status='FAILED', final_attempt=True)
        send_admin_alert(f"Webhook {event_id} failed after {RETRY_ATTEMPTS} attempts")
        return
    
    # Calculate delay in seconds
    delay_seconds = RETRY_DELAYS[attempt_number - 1]
    retry_time = datetime.now() + timedelta(seconds=delay_seconds)
    
    # Schedule retry in DynamoDB (use GSI for querying by retry_time)
    dynamodb.put_item(
        TableName='WebhookRetries',
        Item={
            'event_id': event_id,
            'retry_time': int(retry_time.timestamp()),
            'attempt_number': attempt_number,
            'status': 'SCHEDULED'
        }
    )
```

**Webhook Status Lifecycle:**

```
CREATED
  ↓
SENDING (in progress)
  ├─→ SUCCESS ✅ (Done)
  └─→ FAILED
       ↓
RETRY_1 (schedule retry)
  ├─→ SUCCESS ✅ (Done)
  └─→ FAILED → RETRY_2 → FAILED → ... → RETRY_5
                                           ↓
                                      PERMANENTLY_FAILED ❌
                                      (Alert admin)
```

---

## 9. Database Design

### 9.1 DynamoDB Design

**Why DynamoDB:**
- Fast reads (single-digit ms latency)
- Flexible schema (products have different attributes)
- Free Tier friendly (on-demand pricing)
- Good for semi-structured data

**DynamoDB Tables:**

#### Table 1: Products

```
TableName: Products
BillingMode: PAY_PER_REQUEST (free tier)

Primary Key:
  Partition Key (PK): tenant_id (String)
    Example: "coffee-corner"
  Sort Key (SK): product_id (String)
    Example: "prod-001"

Attributes:
  tenant_id         (String)    - Which store
  product_id        (String)    - Unique product ID
  name              (String)    - Product name
  description       (String)    - Long description
  price             (Number)    - Price in cents
  category_id       (String)    - Category
  image_url         (String)    - S3 URL to image
  inventory_count   (Number)    - How many in stock
  is_active         (Boolean)   - Published/draft
  created_at        (String)    - ISO timestamp
  updated_at        (String)    - ISO timestamp

Access Patterns:
  1. Get product by ID:
     Query with PK=tenant_id, SK=product_id
  
  2. List all products for tenant:
     Query with PK=tenant_id (SK begins_with "prod-")
  
  3. List products by category (optional GSI):
     GSI: PK=tenant_id, SK=category_id
     Query with PK=tenant_id, SK=category_id
```

#### Table 2: Inventory

```
TableName: Inventory

Primary Key:
  Partition Key (PK): tenant_id (String)
  Sort Key (SK): product_id (String)

Attributes:
  tenant_id         (String)    - Which store
  product_id        (String)    - Product reference
  quantity_on_hand  (Number)    - Current stock
  quantity_reserved (Number)    - Reserved for orders
  quantity_available (Number)   - on_hand - reserved
  reorder_point     (Number)    - Low stock threshold
  last_updated      (String)    - Last change time

Access Pattern:
  Get inventory for product:
    Query PK=tenant_id, SK=product_id
```

#### Table 3: WebhookEvents

```
TableName: WebhookEvents

Primary Key:
  Partition Key (PK): tenant_id (String)
  Sort Key (SK): event_id (String)

Attributes:
  event_id          (String)    - Unique event ID
  tenant_id         (String)    - Which store
  event_type        (String)    - "order.created", "inventory.updated"
  payload           (String)    - JSON event data
  webhook_url       (String)    - Destination URL
  status            (String)    - CREATED, SENDING, SUCCESS, FAILED
  http_status_code  (Number)    - Response status
  error_message     (String)    - Error if failed
  retry_count       (Number)    - How many retries
  created_at        (String)    - When event created
  last_attempt_at   (String)    - Last delivery attempt

Global Secondary Index (GSI):
  PK: status (String)
  SK: created_at (String)
  Use: Find all FAILED events for retry
```

#### Table 4: TenantConfig

```
TableName: TenantConfig

Primary Key:
  Partition Key (PK): tenant_id (String)

Attributes:
  tenant_id              (String)    - Store identifier
  store_name             (String)    - Display name
  store_email            (String)    - Contact email
  webhook_url            (String)    - Webhook receiver URL
  webhook_secret         (String)    - Secret for HMAC
  features_enabled       (Map)       - Feature flags
    - pre_orders         (Boolean)
    - loyalty_rewards    (Boolean)
    - inventory_alerts   (Boolean)
  currency               (String)    - "USD", "EUR"
  timezone               (String)    - "America/New_York"
  created_at             (String)    - Account creation
  subscription_tier      (String)    - "FREE", "PRO", "ENTERPRISE"
```

#### Table 5: FeatureFlags

```
TableName: FeatureFlags

Primary Key:
  Partition Key (PK): tenant_id (String)
  Sort Key (SK): flag_name (String)

Attributes:
  tenant_id       (String)    - Store
  flag_name       (String)    - Feature name
  is_enabled      (Boolean)   - On/off
  rollout_percent (Number)    - 0-100 (gradual rollout)
  metadata        (Map)       - Additional config
```

### 9.2 RDS PostgreSQL Design

**Why RDS:**
- ACID transactions (orders must be consistent)
- Complex queries (joins, aggregations for reporting)
- Referential integrity (foreign keys)
- Audit trails

**Database Schema:**

```sql
-- customers table
CREATE TABLE customers (
    customer_id UUID PRIMARY KEY,
    tenant_id VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    address_line1 VARCHAR(255),
    address_line2 VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(50),
    postal_code VARCHAR(20),
    country VARCHAR(100),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_customer_tenant FOREIGN KEY (tenant_id)
        REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    
    INDEX idx_tenant_email (tenant_id, email),
    UNIQUE(tenant_id, email)
);

-- orders table
CREATE TABLE orders (
    order_id UUID PRIMARY KEY,
    tenant_id VARCHAR(50) NOT NULL,
    customer_id UUID NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',  -- PENDING, PROCESSING, SHIPPED, DELIVERED, CANCELLED
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_order_tenant FOREIGN KEY (tenant_id)
        REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    CONSTRAINT fk_order_customer FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id) ON DELETE CASCADE,
    
    INDEX idx_tenant_status (tenant_id, status),
    INDEX idx_tenant_date (tenant_id, created_at DESC)
);

-- order_items table
CREATE TABLE order_items (
    order_item_id UUID PRIMARY KEY,
    order_id UUID NOT NULL,
    product_id VARCHAR(100) NOT NULL,
    product_name VARCHAR(255) NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    total_price DECIMAL(10, 2) NOT NULL,
    
    CONSTRAINT fk_order_item_order FOREIGN KEY (order_id)
        REFERENCES orders(order_id) ON DELETE CASCADE,
    
    INDEX idx_order (order_id)
);

-- payments table
CREATE TABLE payments (
    payment_id UUID PRIMARY KEY,
    tenant_id VARCHAR(50) NOT NULL,
    order_id UUID NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',  -- PENDING, COMPLETED, FAILED, REFUNDED
    method VARCHAR(50) NOT NULL,  -- CARD, PAYPAL, INVOICE
    transaction_id VARCHAR(255),
    error_message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_payment_tenant FOREIGN KEY (tenant_id)
        REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    CONSTRAINT fk_payment_order FOREIGN KEY (order_id)
        REFERENCES orders(order_id) ON DELETE CASCADE,
    
    INDEX idx_tenant_status (tenant_id, status)
);

-- audit_logs table
CREATE TABLE audit_logs (
    log_id UUID PRIMARY KEY,
    tenant_id VARCHAR(50) NOT NULL,
    user_id VARCHAR(100),
    action VARCHAR(100) NOT NULL,  -- CREATE_ORDER, UPDATE_PRODUCT, DELETE_ORDER
    resource_type VARCHAR(50) NOT NULL,  -- ORDER, PRODUCT, CUSTOMER
    resource_id VARCHAR(100),
    changes JSONB,
    ip_address VARCHAR(45),
    user_agent VARCHAR(500),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_audit_tenant FOREIGN KEY (tenant_id)
        REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    
    INDEX idx_tenant_date (tenant_id, created_at DESC),
    INDEX idx_resource (tenant_id, resource_type, resource_id)
);

-- tenants table (if managed in RDS)
CREATE TABLE tenants (
    tenant_id VARCHAR(50) PRIMARY KEY,
    store_name VARCHAR(255) NOT NULL,
    store_email VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

**SQLAlchemy Models:**

```python
# src/app/models/customer.py
from sqlalchemy import Column, String, DateTime, Index, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from src.app.database import Base

class Customer(Base):
    __tablename__ = "customers"
    
    customer_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String(50), ForeignKey("tenants.tenant_id"), nullable=False)
    email = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False)
    phone = Column(String(20))
    address_line1 = Column(String(255))
    address_line2 = Column(String(255))
    city = Column(String(100))
    state = Column(String(50))
    postal_code = Column(String(20))
    country = Column(String(100))
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    orders = relationship("Order", back_populates="customer")
    
    __table_args__ = (
        Index('idx_tenant_email', 'tenant_id', 'email'),
    )
```

---

## 10. Security Model & IAM

### 10.1 AWS IAM Roles

**Lambda Execution Role:**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "CloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-1:ACCOUNT_ID:log-group:/aws/lambda/*"
    },
    {
      "Sid": "DynamoDBAccess",
      "Effect": "Allow",
      "Action": [
        "dynamodb:Query",
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem"
      ],
      "Resource": "arn:aws:dynamodb:us-east-1:ACCOUNT_ID:table/Products"
    },
    {
      "Sid": "RDSAccess",
      "Effect": "Allow",
      "Action": [
        "rds-db:connect"
      ],
      "Resource": "arn:aws:rds-db:us-east-1:ACCOUNT_ID:dbuser:*/postgres_user"
    },
    {
      "Sid": "S3Access",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::saas-platform-storage/*"
    },
    {
      "Sid": "SecretsManagerAccess",
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:prod/*"
    }
  ]
}
```

### 10.2 GitHub Actions OIDC Role

**Trust Relationship:**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:USERNAME/REPO:ref:refs/heads/main"
        }
      }
    }
  ]
}
```

**Permissions:**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "TerraformDeploy",
      "Effect": "Allow",
      "Action": [
        "dynamodb:*",
        "lambda:*",
        "apigateway:*",
        "cognito-idp:*",
        "iam:*",
        "s3:*",
        "rds:*",
        "cloudwatch:*",
        "secretsmanager:*"
      ],
      "Resource": "*"
    }
  ]
}
```

---

## 11. Terraform Module Map

**Directory Structure:**

```
terraform/
├── main.tf                     # Root module orchestration
├── variables.tf               # Root input variables
├── outputs.tf                 # Root outputs
├── providers.tf               # Provider configuration
├── versions.tf                # Required versions
├── terraform.lock.hcl         # Provider hashes (COMMIT THIS)
├── terraform.tfvars.example   # Example variables
│
├── environments/
│   ├── dev/
│   │   ├── terraform.tfvars
│   │   ├── main.tf
│   │   └── backend.tf (state file config)
│   ├── staging/
│   └── production/
│
└── modules/
    ├── cognito/
    │   ├── main.tf            # User pool, client, OIDC providers
    │   ├── variables.tf
    │   └── outputs.tf
    │
    ├── lambda/
    │   ├── main.tf            # Lambda functions
    │   ├── iam.tf             # Execution roles
    │   ├── variables.tf
    │   └── outputs.tf
    │
    ├── api_gateway/
    │   ├── main.tf            # API Gateway + integrations
    │   ├── variables.tf
    │   └── outputs.tf
    │
    ├── dynamodb/
    │   ├── main.tf            # DynamoDB tables
    │   ├── variables.tf
    │   └── outputs.tf
    │
    ├── rds/
    │   ├── main.tf            # RDS cluster
    │   ├── iam.tf             # Database user IAM
    │   ├── variables.tf
    │   └── outputs.tf
    │
    ├── s3/
    │   ├── main.tf            # S3 buckets
    │   ├── variables.tf
    │   └── outputs.tf
    │
    ├── iam/
    │   ├── main.tf            # IAM roles, policies
    │   ├── github_oidc.tf     # GitHub Actions OIDC
    │   ├── variables.tf
    │   └── outputs.tf
    │
    └── cloudwatch/
        ├── main.tf            # CloudWatch logs, metrics, alarms
        ├── variables.tf
        └── outputs.tf
```

---

## 12. Cost Analysis

### 12.1 Free Tier Services

```
AWS Service          Free Tier              Startup Usage
─────────────────────────────────────────────────────────
Lambda               1M invocations/month   ~50k/month ✅ FREE
API Gateway          1M requests/month      ~50k/month ✅ FREE
Cognito              50k MAU                ~10 users  ✅ FREE
DynamoDB             25 GB storage          ~100 MB    ✅ FREE
                     25 write units         ~5 units   ✅ FREE
                     100 read units         ~10 units  ✅ FREE
S3                   5 GB storage           ~100 MB    ✅ FREE
                     20k GET/month          ~100       ✅ FREE
                     2k PUT/month           ~10        ✅ FREE
CloudWatch           5 GB ingestion         ~500 MB    ✅ FREE
                     5 GB retention         ~500 MB    ✅ FREE
RDS                  750 hrs/month          ~720 hrs   ✅ FREE
                     (t3.micro instance)
────────────────────────────────────────────────────────
TOTAL COST:                                            $0/month
```

### 12.2 Monitoring Costs

**What to Monitor:**

```
AWS Billing Dashboard
  → View daily costs by service
  → Set budget alerts ($100/month warning)

Cost Explorer
  → Filter by region (should be us-east-1 only)
  → Filter by service
  → View daily trend

CloudWatch Alarms
  → Alert if DynamoDB capacity exceeds free tier
  → Alert if RDS CPU > 80%
  → Alert if Lambda duration > 5min
```

---

## 13. Free Tier Limitations

### 13.1 What Could Exceed Free Tier

```
RISK AREA          FREE TIER           PROBLEM SCENARIO
──────────────────────────────────────────────────────
DynamoDB           25 GB storage       Product images stored in DynamoDB instead of S3
Read Units         100/month           N+1 queries (inefficient code)
Write Units        25/month            Excessive updates to same item

RDS Database       750 hours/month      Over-provisioned instance size
                                        Continuous backups
                                        Multi-AZ enabled

NAT Gateway        NOT FREE            Accessing internet from Lambda VPC
Data Transfer      1 GB out/month      Downloading large files from S3

Unused Resources                       Forgotten test Lambda functions
                                        Old RDS snapshots
                                        Old S3 buckets
```

### 13.2 Cost Optimization

```
Recommendation                       Why It Matters
────────────────────────────────────────────────────
1. Use S3 for images, not DynamoDB   S3 is built for files
2. Use on-demand DynamoDB             Scales to free tier for startup
3. Use t3.micro for RDS              Smallest, cheapest instance
4. Lambda in public VPC              Avoid NAT Gateway
5. Daily cost monitoring             Catch surprises early
6. Weekly cleanup                    Delete old test resources
7. Set billing alerts                Get warnings before bills
8. No cross-region replication       Avoid data transfer costs
```

---

## 14. Terraform Module Execution Order

**Dependency Graph:**

```
1. IAM (roles needed by everything)
   ↓
2. Secrets Manager (credentials)
   ↓
3. Cognito (user management)
   ├─→ 4. DynamoDB (fast data)
   ├─→ 5. RDS (relational data)
   ├─→ 6. S3 (file storage)
   ├─→ 7. Lambda (business logic)
   │   ├─→ (depends on: Cognito, DynamoDB, RDS, S3, Secrets)
   │   ├─→ 8. API Gateway (expose Lambda)
   │   └─→ 9. CloudWatch (logs & monitoring)
```

**Apply Order:**

```bash
1. terraform plan
   # Validates all modules

2. terraform apply
   # AWS creates all resources in dependency order
   # Typically takes 5-10 minutes
```

---

## 15. Security Principles

### 15.1 Defense in Depth

```
Layer 1: Network
  → Lambda in VPC
  → RDS private subnet
  → S3 bucket private access

Layer 2: Identity
  → Cognito authentication
  → JWT validation
  → IAM roles

Layer 3: Application
  → Tenant ID validation
  → Role-based access control
  → Input validation

Layer 4: Data
  → Encryption at rest (RDS, S3, DynamoDB)
  → Encryption in transit (TLS)
  → Secrets Manager for credentials

Layer 5: Monitoring
  → CloudWatch logging
  → Audit trails
  → Anomaly detection
```

### 15.2 Principle of Least Privilege

**Example: Product Lambda**

```
Needs:
  ✅ Read/write Products DynamoDB table
  ✅ Read Inventory DynamoDB table
  ✅ Put product images to S3

Does NOT need:
  ❌ Access to Orders table (not product's concern)
  ❌ Access to Payments table
  ❌ Access to other S3 buckets
  ❌ Access to RDS database
  ❌ Lambda CreateFunction permission
  ❌ CloudFormation access
```

---

## 16. AWS Learning Summary

### What You Now Understand:

✅ **Lambda:**
  - Serverless function execution
  - Cold starts
  - Stateless architecture
  - Event-driven triggering

✅ **API Gateway:**
  - HTTP endpoint routing
  - Request/response transformation
  - Rate limiting
  - CORS

✅ **Cognito:**
  - User Pool management
  - JWT token generation
  - OIDC integration
  - Custom attributes (tenant_id)

✅ **DynamoDB:**
  - Partition key + sort key design
  - Query patterns
  - On-demand billing
  - TTL for auto-cleanup

✅ **RDS PostgreSQL:**
  - ACID transactions
  - Referential integrity
  - Relationship modeling
  - Migration with Alembic

✅ **S3:**
  - Object storage
  - Bucket policies
  - Lifecycle rules
  - Encryption

✅ **IAM:**
  - Role-based access control
  - Least privilege principle
  - OIDC federation
  - Temporary credentials

✅ **Multi-tenancy:**
  - Tenant isolation (5 layers)
  - Authorization patterns
  - Cost sharing
  - Feature flags per tenant

---

## Document Status

**Created:** 2026-08-05  
**Phase:** 2 of 9 (BMAD)  
**Status:** ✅ COMPLETE - Ready for Phase 3

**What was delivered:**
- ✅ System context diagram (users → AWS platform)
- ✅ Container diagram (API Gateway → Lambda → DynamoDB/RDS/S3)
- ✅ Deployment diagram (GitHub → OIDC → Terraform → AWS)
- ✅ Tenant isolation strategy (5-layer defense)
- ✅ Authentication flow (JWT generation & validation)
- ✅ OIDC flow (Google/GitHub/Microsoft login)
- ✅ Webhook architecture (event → HMAC → retry)
- ✅ DynamoDB design (tables & access patterns)
- ✅ RDS design (schema & SQLAlchemy models)
- ✅ Security model (IAM roles & policies)
- ✅ Terraform module map (directory structure)
- ✅ Cost analysis (free tier strategy)
- ✅ AWS learning summary

---

**BMAD Phase 2 is COMPLETE.**

### Key Takeaways:

1. **Multi-tenant isolation** happens at 5 layers: auth, app, database, storage, authorization
2. **Serverless scales automatically** - no capacity planning
3. **Free Tier is generous** - platform costs $0 at startup scale
4. **OIDC enables social login** - better UX than passwords
5. **Webhooks enable integrations** - Coffee Corner owns the URL
6. **Terraform is the source of truth** - no manual AWS console clicks
7. **IAM follows least privilege** - each Lambda has minimal permissions
8. **JWT is immutable** - tenant_id cannot be forged
9. **Database split** - DynamoDB for speed, RDS for consistency
10. **Defense in depth** - multiple layers of security

---

**STOP.**

### Ready to Proceed?

Next phase will be **BMAD Phase 3: Terraform Foundation**

This will create:
- Terraform provider configuration
- IAM roles & policies
- GitHub Actions OIDC
- DynamoDB table definitions
- S3 bucket configuration
- Cognito User Pool setup
- RDS database instance

**Reply "Continue" to proceed to BMAD Phase 3.**