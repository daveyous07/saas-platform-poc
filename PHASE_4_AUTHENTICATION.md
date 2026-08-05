# BMAD Phase 4: Authentication & Users

**Status:** ✅ COMPLETE  
**Date:** 2026-08-05  
**Previous Phase:** ✅ BMAD Phase 3: Terraform Foundation

---

## Overview

Phase 4 implements authentication and authorization for the multi-tenant SaaS platform using FastAPI and AWS Cognito.

### What Was Created

**Python Application Structure:**
```
src/app/
├── __init__.py
├── main.py                 # FastAPI app initialization
├── config.py              # Configuration management
├── auth/
│   └── cognito.py        # Cognito JWT validation
├── middleware/
│   └── tenant.py         # Tenant context extraction
├── schemas/
│   └── user.py          # Pydantic models
└── (routes, services, repositories - coming in Phase 5)

scripts/
└── seed_cognito_users.py # Create test users

tests/
└── test_authentication.py # Authentication tests

requirements.in            # Python dependencies
requirements.lock.txt      # Locked dependencies (to be generated)
.env.example              # Environment variables
Dockerfile                # Production Docker image
```

---

## Key Components Explained

### 1. Cognito JWT Validation (`src/app/auth/cognito.py`)

**Why:**
- Every API request must validate JWT token
- Token proves user identity
- Token contains tenant_id (immutable)

**How it works:**

```
1. Client logs in with Cognito
   └─→ Receives JWT token (signed by Cognito private key)

2. Client sends API request with JWT
   Authorization: Bearer <token>

3. Lambda receives request
   └─→ Extracts token from Authorization header

4. Lambda validates token
   ├─→ Get Cognito public key (JWKS endpoint)
   ├─→ Verify JWT signature (proves it came from Cognito)
   ├─→ Check issuer (must be our Cognito User Pool)
   ├─→ Check expiration (not expired)
   └─→ Extract claims (tenant_id, role, email)

5. Lambda attaches context to request
   └─→ Proceed to route handler

6. Route handler has access to:
   ├─→ request.state.user (UserInfo)
   ├─→ request.state.tenant_id
   └─→ request.state.correlation_id (for tracing)
```

**Security:**
- ✅ JWT signature verified (can't forge)
- ✅ Issuer verified (comes from our Cognito)
- ✅ Expiration checked (time-limited access)
- ✅ Tenant ID immutable (can't change which store)

### 2. Tenant Context Middleware (`src/app/middleware/tenant.py`)

**Purpose:**
- Every request must be tied to a tenant
- Extract tenant from JWT (not request body)
- Enforce tenant isolation

**Security Checks:**

```python
# ❌ DON'T trust this (attacker controls)
tenant_id = request.query_params.get("tenant_id")

# ✅ DO trust this (Cognito verified)
tenant_id = jwt_claims["custom:tenant_id"]
```

**Request Flow:**

```
Incoming Request
    ↓
Extract JWT from Authorization header
    ↓
Validate JWT with Cognito
    ↓
Extract claims
    ↓
Extract tenant_id from JWT (IMMUTABLE)
    ↓
Check tenant allowed (in ALLOWED_TENANTS list)
    ↓
Create RequestContext
    └─→ user: UserInfo
    └─→ tenant_id: str
    └─→ correlation_id: str (for tracing)
    ↓
Attach to request.state
    ↓
Proceed to route handler
```

**Correlation ID:**
- Unique per request
- Included in all logs
- Included in response headers
- Useful for debugging across services

### 3. Role-Based Authorization (RBAC)

**Roles:**

```
SUPER_ADMIN       - Platform administrator (manage all tenants)
TENANT_ADMIN      - Store owner (manage own store)
MANAGER           - Store manager (manage operations)
STAFF             - Staff member (daily operations)
CUSTOMER          - Customer (can only create orders)
```

**Permission Matrix:**

| Action | SUPER_ADMIN | TENANT_ADMIN | MANAGER | STAFF | CUSTOMER |
|--------|---|---|---|---|---|
| Create Product | ✓ | ✓ | ✗ | ✗ | ✗ |
| Update Product | ✓ | ✓ | ✓ | ✗ | ✗ |
| Delete Product | ✓ | ✓ | ✗ | ✗ | ✗ |
| Create Order | ✗ | ✓ | ✓ | ✓ | ✓ |
| Manage Users | ✓ | ✓ | ✗ | ✗ | ✗ |
| View Reports | ✓ | ✓ | ✓ | ✗ | ✗ |

**Usage in routes:**

```python
from src.app.middleware.tenant import require_role

@app.post("/products")
@require_role("TENANT_ADMIN", "MANAGER")  # Only these roles
async def create_product(request: Request):
    context = get_request_context(request)
    # User has been verified to be TENANT_ADMIN or MANAGER
    # User's tenant_id is verified
    ...
```

### 4. FastAPI Application (`src/app/main.py`)

**Structure:**

```python
app = FastAPI()

# Middleware (executed for every request)
├─→ CORSMiddleware (allow cross-origin requests)
└─→ TenantContextMiddleware (authenticate & extract context)

# Exception handlers (catch errors)
├─→ HTTP exceptions (400, 401, 403, 500, etc.)
└─→ Unexpected exceptions (log and return 500)

# Routes
├─→ GET /health (no auth required - for monitoring)
├─→ GET /ready (no auth required - health check)
└─→ (Protected routes will be added in Phase 5)
```

**CORS Configuration:**

```python
allow_origins = [
    "http://localhost:3000",  # Frontend (dev)
    "http://localhost:8000",  # Alternative dev
    "http://localhost:8080",  # Another dev port
]
```

In production, set to actual domain.

### 5. User Schemas (`src/app/schemas/user.py`)

**Purpose:**
- Validate request/response data
- Type hints for IDE autocomplete
- Automatic OpenAPI documentation

**Types:**

```python
UserRole          # Enum: TENANT_ADMIN, MANAGER, etc.
UserInfo          # User data from JWT
RequestContext    # Context available in handlers
LoginRequest      # Login form data
TokenResponse     # OAuth2 tokens
CreateUserRequest # Admin creates user
```

---

## Setting Up & Running

### 1. Configure Environment

```bash
# Copy example
cp .env.example .env

# Edit with your values
vim .env
```

**Required values (from Terraform output):**
```bash
terraform output cognito_user_pool_id
terraform output cognito_client_id
terraform output rds_endpoint
terraform output s3_bucket_name
```

### 2. Install Dependencies

```bash
# Generate locked requirements (reproducible builds)
pip install pip-tools
pip-compile --generate-hashes requirements.in

# Install with hashing (supply chain security)
pip install --require-hashes -r requirements.lock.txt
```

### 3. Seed Test Users

```bash
python scripts/seed_cognito_users.py \
    --user-pool-id $(terraform output -raw cognito_user_pool_id) \
    --region us-east-1 \
    --password "TempPassword123!"
```

This creates:
- Coffee Corner: admin@coffee.com (TENANT_ADMIN)
- Tech Haven: admin@tech.com (TENANT_ADMIN)
- Pet Paradise: admin@pet.com (TENANT_ADMIN)

### 4. Run Application

**Local development:**
```bash
python -m uvicorn src.app.main:app --reload
```

**Production (Docker):**
```bash
docker build -t saas-platform .
docker run -p 8000:8000 \
    --env-file .env \
    saas-platform
```

### 5. Test Authentication

```bash
# 1. Get JWT token from Cognito
aws cognito-idp admin-initiate-auth \
    --user-pool-id <pool-id> \
    --client-id <client-id> \
    --auth-flow ADMIN_NO_SRP_AUTH \
    --auth-parameters USERNAME=admin@coffee.com,PASSWORD=NewPassword123!

# 2. Copy the IdToken from response

# 3. Call protected endpoint
curl -H "Authorization: Bearer <token>" \
    http://localhost:8000/health
```

### 6. Run Tests

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_authentication.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

---

## AWS Concepts Explained

### JWT (JSON Web Token)

**Structure:**
```
eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.  ← Header (algorithm, type)
eyJzdWIiOiIxMjM0NTY3ODkwIn0.               ← Payload (claims/data)
jjyq1234567890abcdefghijklmnopqrstuvwxyz  ← Signature (proof it's from Cognito)
```

**What each part means:**

Header:
```json
{
  "alg": "RS256",   // Algorithm (RS256 = RSA with SHA256)
  "typ": "JWT",     // Type
  "kid": "abcd1234" // Key ID (which Cognito key signed this)
}
```

Payload (Claims):
```json
{
  "sub": "user-123",                    // Subject (user ID)
  "email": "admin@coffee.com",          // Email
  "custom:tenant_id": "coffee-corner",  // CUSTOM CLAIM (tenant)
  "custom:role": "TENANT_ADMIN",        // CUSTOM CLAIM (role)
  "aud": "cognito-client-id-123",       // Audience (who this token is for)
  "iss": "https://cognito-idp...",      // Issuer (who created this)
  "exp": 1691238167,                    // Expiration time
  "iat": 1691234567                     // Issued at time
}
```

Signature:
```
HMAC-SHA256(
  base64(header) + "." + base64(payload),
  cognito_private_key
)
```

**Why immutable:**
- Signature prevents tampering
- If you change tenant_id in payload, signature fails verification
- Cognito public key verifies signature (proves it came from Cognito)

### Cognito Custom Attributes

**Why needed:**
- Standard JWT doesn't have tenant info
- Add custom:tenant_id to User Pool schema
- Cognito includes in issued JWT
- Immutable after user creation

**How to add:**
```bash
# In Terraform (already done)
schema {
  name = "tenant_id"
  attribute_data_type = "String"
  mutable = false  # Can't change after creation
  required = true
}
```

**When user is created:**
```bash
aws cognito-idp admin-create-user \
    --user-attributes \
    Name=email,Value=admin@coffee.com \
    Name=custom:tenant_id,Value=coffee-corner \  # Set once
    Name=custom:role,Value=TENANT_ADMIN
```

**User can't change it:**
```python
# Even if attacker compromises account:
cognito.update_user_attributes(
    AccessToken=token,
    UserAttributes=[
        {"Name": "custom:tenant_id", "Value": "tech-haven"}  # FAILS - mutable=false
    ]
)
# ERROR: Attribute is read-only
```

---

## Testing Tenant Isolation

**Scenario 1: Valid Request**
```
Admin from Coffee Corner
├─ JWT contains: tenant_id = "coffee-corner"
├─ Requests: GET /products
├─ Application uses: WHERE tenant_id = "coffee-corner"
└─ Result: ✅ Returns Coffee Corner products
```

**Scenario 2: Forged Tenant**
```
Admin from Coffee Corner tries to hack Tech Haven
├─ Manually changes request to: ?tenant_id=tech-haven
├─ But JWT still contains: tenant_id = "coffee-corner"
├─ Application ignores request parameter, uses JWT value
├─ Application uses: WHERE tenant_id = "coffee-corner"
└─ Result: ✅ Still returns Coffee Corner (hack failed)
```

**Scenario 3: Expired Token**
```
User with expired JWT
├─ Token exp time has passed
├─ Middleware validates expiration
├─ JWT validation fails
└─ Result: ❌ 401 Unauthorized (access denied)
```

**Scenario 4: Invalid Signature**
```
Attacker creates fake JWT (without Cognito's private key)
├─ Middleware gets public key from Cognito JWKS
├─ Tries to verify signature
├─ Signature doesn't match (attacker can't sign with Cognito's key)
├─ Verification fails
└─ Result: ❌ 401 Unauthorized (token rejected)
```

---

## Spring Boot Comparison

If you're familiar with Spring Boot:

| Spring Boot | FastAPI | Purpose |
|---|---|---|
| `@Configuration` | `get_settings()` | Load config |
| `@Bean` | Dependency injection | Singleton services |
| `@RestController` | `@app.get()` | Define routes |
| `@RequestMapping` | `@app.post()` | Route path |
| `HttpServletRequest` | `Request` | Request object |
| `SecurityContext` | `request.state` | User context |
| `@PreAuthorize` | `@require_role()` | Authorization |
| Spring Security | Cognito + middleware | Authentication |
| `@Valid` | Pydantic models | Validation |
| JUnit | pytest | Tests |
| Jackson | Pydantic | Serialization |

---

## Next Steps

**Phase 5: Python Backend** will add:
- Product management routes (GET, POST, PUT, DELETE)
- Order management routes
- Inventory management routes
- DynamoDB access layer (repositories)
- Order service (business logic)
- Error handling and validation

At that point, we'll have:
```
Request
  ↓
Middleware (validate JWT, extract tenant)
  ↓
Route handler (receive RequestContext)
  ↓
Service layer (business logic)
  ↓
Repository layer (database access)
  ↓
DynamoDB/RDS (filtered by tenant_id)
  ↓
Response
```

---

## Learning Outcomes

You now understand:

✅ **JWT Authentication**
- How JWT tokens work (header, payload, signature)
- Why signature prevents tampering
- How Cognito signs tokens

✅ **Tenant Isolation**
- Why tenant_id must come from JWT (not request)
- How to make tenant_id immutable in Cognito
- How to enforce tenant filtering in code

✅ **FastAPI Patterns**
- Middleware for cross-cutting concerns
- Dependency injection
- Exception handling
- Pydantic for validation

✅ **Security Principles**
- Never trust client-provided tenant ID
- Always verify JWT signature
- Implement role-based authorization
- Log security events with correlation IDs

✅ **Multi-tenancy**
- Each user belongs to exactly one tenant
- Tenant ID embedded in JWT (immutable)
- Every database query filters by tenant_id
- Storage isolated by tenant folder

---

## STOP

**BMAD Phase 4 is COMPLETE.**

### Summary of Phase 4:

**Created:**
- ✅ FastAPI application with Cognito integration
- ✅ JWT validation middleware
- ✅ Tenant context extraction
- ✅ Role-based access control
- ✅ User schemas (Pydantic)
- ✅ Cognito user seeding script
- ✅ Authentication tests
- ✅ Dockerfile (production-ready)
- ✅ Environment configuration

**AWS Concepts Learned:**
- JWT and claims
- Cognito custom attributes
- Immutable fields
- Token expiration
- JWKS for key distribution
- Signature verification

**Security Principles:**
- Defense in depth (multiple checks)
- Least privilege (minimal permissions)
- Immutable tenant ID (can't override)
- Correlation IDs (traceability)

---

### Ready for BMAD Phase 5?

**Phase 5: Python Backend** will implement:
- Product API routes
- Order API routes
- Inventory API routes
- DynamoDB repositories
- Service layer (business logic)
- Error handling

**Reply "Continue" to proceed to BMAD Phase 5: Python Backend.**
