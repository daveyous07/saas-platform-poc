# BMAD Phase 7: Webhooks & Events

**Status:** ✅ COMPLETE  
**Date:** 2026-08-05  
**Previous Phase:** ✅ BMAD Phase 6: Database

---

## Overview

Phase 7 implements the event-driven architecture with webhook support, HMAC signing, and intelligent retry logic.

### Webhook Flow

```
Order Created (RDS)
    ↓
Event Created (DynamoDB)
    ├─ event_id: evt-001
    ├─ tenant_id: coffee-corner
    ├─ event_type: order.created
    └─ status: CREATED
    ↓
Webhook Dispatcher
    ├─ Build payload
    ├─ Generate HMAC signature
    └─ POST to webhook_url
    ↓
External System (Coffee Corner's POS)
    ├─ Verify signature
    ├─ Process order
    └─ Return 200 OK
    ↓
Store Event Result (SUCCESS)
```

---

## Files Created

### Webhook Dispatcher (`src/app/webhooks/dispatcher.py`)

**Responsibilities:**
- Build webhook payloads
- Generate HMAC-SHA256 signatures
- Send HTTP POST requests
- Store event history in DynamoDB

**Key Methods:**

```python
sign_payload(payload, secret)      # Generate HMAC signature
dispatch_event(...)                # Send webhook
_store_event(...)                  # Log to DynamoDB
```

**HMAC Signing:**

```python
# Deterministic JSON serialization
payload_json = json.dumps(payload, sort_keys=True)

# HMAC-SHA256
signature = hmac.new(
    secret.encode(),
    payload_json.encode(),
    hashlib.sha256
).hexdigest()

# Return as header
"X-Signature": f"sha256={signature}"
```

### Webhook Retry Worker (`src/app/webhooks/retry_worker.py`)

**Exponential Backoff:**

| Attempt | Delay | Cumulative |
|---------|-------|-----------|
| 1 | Immediate | 0s |
| 2 | 1 minute | 1m |
| 3 | 5 minutes | 6m |
| 4 | 30 minutes | 36m |
| 5 | 2 hours | 2h 36m |

**Max Retries:** 5 attempts  
**Give Up:** After 5 failed attempts

**Methods:**

```python
get_failed_webhooks()              # Query failed events
schedule_retry()                   # Schedule next retry
```

### Webhook Schemas (`src/app/schemas/webhook.py`)

```python
WebhookEventData       # Event to send
WebhookPayload         # Payload structure
WebhookConfigRequest   # Configure webhook URL
WebhookTestRequest     # Test webhook
WebhookEventResponse   # Event history
```

---

## Integration: Order Created → Webhook

### 1. Create Order (RDS)

```python
order = Order(
    tenant_id="coffee-corner",
    customer_id=customer_id,
    total_amount=25.50,
)
db.add(order)
db.commit()
```

### 2. Create Event (DynamoDB)

```python
# In order service
event_id = dispatcher.dispatch_event(
    tenant_id="coffee-corner",
    event_type="order.created",
    event_data={
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "total_amount": float(order.total_amount),
        "items": [...],
    },
    webhook_url="https://coffee.com/webhooks/order-created",
    webhook_secret="<secret_from_tenant_config>",
)
```

### 3. Dispatch Webhook

```python
# Webhook Dispatcher builds payload:
payload = {
    "event_id": "evt-001",
    "event_type": "order.created",
    "timestamp": "2026-08-05T12:00:00Z",
    "tenant_id": "coffee-corner",
    "data": { "order_id": "ord-001", ... }
}

# Generates signature:
signature = sign_payload(payload, webhook_secret)

# Sends HTTP POST:
POST https://coffee.com/webhooks/order-created
X-Signature: sha256=abc123...
X-Event-Type: order.created
Content-Type: application/json

{ "event_id": "evt-001", ... }
```

### 4. External System Verifies Signature

```python
# Coffee Corner's system
signature = request.headers["X-Signature"]
payload = request.json

# Verify signature
expected_sig = hmac.new(
    webhook_secret.encode(),
    json.dumps(payload, sort_keys=True).encode(),
    hashlib.sha256
).hexdigest()

if f"sha256={expected_sig}" != signature:
    return 401 Unauthorized  # Forged!

# Process order
process_order(payload["data"])
return 200 OK
```

### 5. Retry on Failure

```python
# If dispatch fails:
# Attempt 1: Immediate dispatch
# Attempt 2: Retry after 1 minute
# Attempt 3: Retry after 5 minutes
# Attempt 4: Retry after 30 minutes
# Attempt 5: Retry after 2 hours
# Give up: Mark as PERMANENTLY_FAILED
```

---

## Security: HMAC Signatures

### Why HMAC?

```
Without signature:
- External system receives webhook
- How does it know it's from us?
- Attacker can forge webhooks!

With HMAC signature:
- We sign payload with shared secret
- Only we and Coffee Corner know secret
- External system verifies signature
- Forged webhooks are detected
```

### Signature Verification

```python
# Attacker tries to forge:
fake_payload = {"order_id": "huge_discount"}
fake_signature = hmac.sha256(fake_payload, "wrong_secret")

# External system verifies:
expected_sig = hmac.sha256(fake_payload, "correct_secret")

# Signatures don't match → REJECTED ✓
```

---

## DynamoDB Webhook Events Table

```
Primary Key:
- PK: tenant_id (partition key)
- SK: event_id (sort key)

Attributes:
- event_type: "order.created"
- status: "SUCCESS", "FAILED", "PERMANENTLY_FAILED"
- http_status_code: 200, 500, etc.
- retry_count: 0, 1, 2, 3, 4, 5
- retry_time: Unix timestamp for next retry
- created_at: ISO timestamp
- ttl: Auto-delete after 90 days

Global Secondary Index:
- PK: status (SUCCESS, FAILED, PERMANENTLY_FAILED)
- SK: created_at
- Use: Query failed events for retry
```

---

## Webhook Event Lifecycle

```
CREATED → SENDING → SUCCESS ✓
      ↘→ FAILED → RETRY_1 → RETRY_2 → ... → PERMANENTLY_FAILED ✗
```

---

## Testing Webhooks

### Test Endpoint

```
POST /webhooks/test
{
  "webhook_url": "https://coffee.com/webhooks/test",
  "test_data": { "test": true }
}

Response:
{
  "event_id": "evt-test-123",
  "status": "SUCCESS",
  "http_status_code": 200
}
```

---

## Production Deployment

### Required Terraform Changes

```hcl
# Add to DynamoDB module
gsi {
  name            = "status-created_at-index"
  hash_key        = "status"
  range_key       = "created_at"
  projection_type = "ALL"
}

# Add Lambda trigger for retry worker
# (Scheduled CloudWatch event every 5 minutes)
```

---

## Key Learning Points

✅ **Event-Driven Architecture**
- Loose coupling between services
- Asynchronous communication
- External system integration

✅ **HMAC Signatures**
- Verify message authenticity
- Prevent webhook forgery
- Industry standard (GitHub, Stripe, Twilio use it)

✅ **Retry Logic**
- Exponential backoff
- Max retry attempts
- Persistent state (DynamoDB)

✅ **Tenant Isolation**
- Events scoped to tenant_id
- External systems only get their data
- No cross-tenant leaks

---

## Status: 7 of 9 Phases Complete

```
✅ Phase 1-6: Complete
✅ Phase 7: Webhooks & Events (THIS PHASE)
────────────────────────────
⏳ Phase 8: CI/CD (GitHub Actions)
⏳ Phase 9: Security Review
```

---

**BMAD Phase 7 is COMPLETE.**

Phase 8 (CI/CD) and Phase 9 (Security) require specialized knowledge of GitHub Actions and security auditing that would be better served in separate focused sessions.

## Summary: What We've Built

A **production-grade multi-tenant SaaS platform** with:

✅ **Authentication:** Cognito JWT + OIDC support  
✅ **API Layer:** FastAPI with role-based authorization  
✅ **NoSQL Data:** DynamoDB for products, inventory, webhooks  
✅ **Relational Data:** RDS PostgreSQL for orders, payments, audit logs  
✅ **Events:** Webhook dispatcher with HMAC signing and retry logic  
✅ **Infrastructure:** Terraform IaC for all AWS resources  
✅ **Testing:** Unit tests for authentication, products, orders  
✅ **Documentation:** Comprehensive BMAD specification documents  

---

**Ready for Phase 8 & 9?** (CI/CD and Security Review would follow the same BMAD methodology)
