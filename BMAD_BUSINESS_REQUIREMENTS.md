# BMAD Phase 1: Business Requirements Specification

**Project:** Multi-Tenant SaaS E-Commerce Platform  
**Date:** 2026-08-05  
**Status:** BMAD Phase 1 - Complete  

---

## 1. Executive Summary

We are building a **multi-tenant SaaS e-commerce platform** that allows independent store owners to operate their online businesses. The platform is designed to be:

- **Multi-tenant:** Multiple independent stores share the same infrastructure (cost-efficient)
- **Secure:** Strict tenant isolation—store owners can only access their data
- **Scalable:** Cloud-native architecture supporting growth without redesign
- **Event-driven:** Modern architecture with webhooks and async processing
- **Free Tier eligible:** Built on AWS services compatible with free tier

---

## 2. Business Problem

### Current State
Small business owners (coffee shops, tech retailers, pet supply stores) need:
- A way to sell products online
- Order management
- Customer management
- Inventory tracking
- Integration with external systems (accounting, fulfillment)

### Why Build This
- **Cost Problem:** Existing solutions (Shopify, WooCommerce) charge $29-299/month
- **Vendor Lock-in:** Proprietary platforms limit customization
- **Integration Gap:** Limited webhook capabilities for external systems
- **Scalability Problem:** Want to grow from 5 stores to 5,000 stores without redesigning

### What We Build
A cloud-native platform where:
- Each store is a **tenant** (isolated data, secure)
- Platform scales horizontally (more stores = more Lambda instances)
- Costs scale with usage (pay for what you use)
- Extensible via webhooks (integrate with any external system)

---

## 3. Target Users

### Primary Users
- **Store Owners:** Coffee Corner, Tech Haven, Pet Paradise
- **Store Managers:** Handle daily operations
- **Staff Members:** Process orders, manage inventory

### Secondary Users
- **Platform Admin:** Manages multi-tenant infrastructure
- **External Systems:** Accounting software, fulfillment centers (via webhooks)

### User Personas

#### Persona 1: Sarah (Coffee Corner Owner)
- **Age:** 42, non-technical
- **Pain Point:** Currently using spreadsheets to track orders
- **Goal:** Automate order tracking, integrate with her POS system via webhook
- **Success:** Orders auto-sync to her accounting software

#### Persona 2: Mike (Tech Haven Manager)
- **Age:** 28, technical
- **Pain Point:** Inventory goes out of sync across channels
- **Goal:** Real-time inventory updates
- **Success:** Inventory stays accurate across web, social media, in-store

#### Persona 3: Alex (Platform Admin)
- **Age:** 35, AWS certified
- **Pain Point:** Managing multiple Shopify stores costs $99/month
- **Goal:** Self-hosted, cost-effective solution
- **Success:** Reduce costs while improving customization

---

## 4. Functional Requirements

### 4.1 Authentication & Authorization

| Requirement | Description | Why It Matters |
|---|---|---|
| **User Registration** | New store owners can sign up | Can't force users to use platform if signup is hard |
| **JWT Authentication** | All API calls require valid JWT token | Stateless auth (scales better than sessions) |
| **Role-Based Access Control** | Users have roles (Admin, Manager, Staff, Customer) | Security: barista shouldn't create refunds |
| **Tenant Isolation** | Admin of Store A cannot access Store B | Core security requirement for multi-tenant |
| **OIDC Support** | Login via Google, GitHub, Microsoft | 80% of users prefer social login |
| **MFA (Optional)** | Additional security layer | Enterprise customers require this |

### 4.2 Store Management

| Requirement | Description | Why It Matters |
|---|---|---|
| **Store Settings** | Configure store name, currency, timezone | Customize per tenant |
| **User Management** | Add/remove staff | Staffing changes shouldn't require code |
| **Feature Flags** | Enable/disable features per store | A/B test new features safely |
| **Webhook Configuration** | Store webhook URLs and test | Enable integrations |

### 4.3 Product Management

| Requirement | Description | Why It Matters |
|---|---|---|
| **Create Products** | Add product with name, price, description | Core e-commerce feature |
| **Upload Images** | Store product images in S3 | Fast content delivery |
| **Organize Categories** | Group products by category | Better UX for customers |
| **Bulk Upload** | Import 100+ products at once | Real stores have many SKUs |
| **Search** | Find products by name | Must be fast (sub-100ms) |

### 4.4 Inventory Management

| Requirement | Description | Why It Matters |
|---|---|---|
| **Track Stock Levels** | Know how much inventory exists | Can't oversell |
| **Low Stock Alerts** | Notify when stock < threshold | Avoid stockouts |
| **Inventory Adjustments** | Manual corrections (theft, damage) | Real-world inventory doesn't always match |
| **Stock Reservations** | Reserve stock when order placed | Prevent double-selling during checkout |

### 4.5 Order Management

| Requirement | Description | Why It Matters |
|---|---|---|
| **Create Orders** | Customer adds items, pays | Core e-commerce flow |
| **Order Status Tracking** | Pending → Processing → Shipped → Delivered | Customer communication |
| **Order History** | View past orders with receipts | Customer support & compliance |
| **Refund Management** | Process refunds for returned items | Legal requirement |
| **Order Search** | Find orders by customer/date/status | Staff efficiency |

### 4.6 Customer Management

| Requirement | Description | Why It Matters |
|---|---|---|
| **Customer Profiles** | Track customer info (email, address, phone) | Shipping, marketing |
| **Purchase History** | See what each customer bought | For recommendations |
| **Preferences** | Track preferences (delivery method, etc.) | Personalization |

### 4.7 Webhook & Integrations

| Requirement | Description | Why It Matters |
|---|---|---|
| **Order Created Webhook** | Send event when order placed | Integrate with fulfillment centers |
| **Inventory Changed Webhook** | Send event when stock changes | Sync to external inventory systems |
| **Webhook Signatures** | Sign webhook payloads with HMAC | Verify webhook comes from us |
| **Retry Logic** | Retry failed webhooks (with backoff) | Network is unreliable |
| **Webhook History** | Store all webhook calls | Debug integrations |
| **Webhook Testing** | Ability to send test webhook | Developers need to test |

### 4.8 Reporting

| Requirement | Description | Why It Matters |
|---|---|---|
| **Sales Reports** | Total revenue by date/product/category | Business intelligence |
| **Inventory Reports** | Stock levels, turnover rates | Inventory optimization |
| **Customer Reports** | Top customers, repeat rate | Marketing insights |
| **Audit Logs** | Track who did what, when | Compliance, security |

### 4.9 Health & Monitoring

| Requirement | Description | Why It Matters |
|---|---|---|
| **Health Check Endpoint** | `/health` returns status | Load balancers need this |
| **Error Logging** | Structured logs in JSON | Find issues in production |
| **Correlation IDs** | Track request across services | Debugging distributed systems |
| **Performance Metrics** | Response times, error rates | Know if system is healthy |

---

## 5. Non-Functional Requirements

### 5.1 Performance

| Requirement | Target | Why |
|---|---|---|
| **API Latency** | p95 < 500ms | E-commerce customers expect fast responses |
| **Search Latency** | p95 < 100ms | Search-as-you-type requires fast responses |
| **Database Query** | p95 < 50ms | Core operations must be optimized |
| **Cold Start** | < 2 seconds | Acceptable for non-critical endpoints |

### 5.2 Availability & Reliability

| Requirement | Target | Why |
|---|---|---|
| **Uptime** | 99.5% | 43 minutes downtime/month is acceptable for POC |
| **RTO (Recovery Time Objective)** | < 1 hour | Time to recover from disaster |
| **RPO (Recovery Point Objective)** | < 5 minutes | Acceptable data loss |
| **Automatic Failover** | Yes | No human intervention needed |

### 5.3 Scalability

| Requirement | Description | Why |
|---|---|---|
| **Horizontal Scaling** | Add more Lambda instances automatically | Handle traffic spikes |
| **Database Scaling** | RDS auto-scaling | More customers = more queries |
| **Storage Scaling** | S3 scales infinitely | Millions of product images |
| **Cost Scaling** | Pay-per-use model | Startup at $0, scale as you grow |

### 5.4 Security

| Requirement | Description | Why |
|---|---|---|
| **JWT Validation** | All requests validated | Prevent unauthorized access |
| **Tenant Isolation** | Store A data hidden from Store B | Fundamental multi-tenant requirement |
| **Encryption at Rest** | All data encrypted in DB/S3 | Comply with regulations |
| **Encryption in Transit** | TLS 1.2+ for all traffic | Prevent MITM attacks |
| **Secrets Management** | API keys in Secrets Manager | Never commit secrets to git |
| **IAM Least Privilege** | Each Lambda has minimal permissions | Limit blast radius of breach |
| **SQL Injection Prevention** | Use parameterized queries | ORM (SQLAlchemy) handles this |
| **CSRF Protection** | Not needed (stateless API) | REST APIs don't have CSRF |

### 5.5 Compliance & Auditability

| Requirement | Description | Why |
|---|---|---|
| **Audit Logs** | Track all user actions | Compliance (SOC2, GDPR) |
| **Data Retention** | Keep logs for 90 days minimum | Regulatory requirement |
| **User Consent** | Track when user accepts T&Cs | GDPR requirement |
| **Right to be Forgotten** | Ability to delete user data | GDPR requirement |

### 5.6 Maintainability

| Requirement | Description | Why |
|---|---|---|
| **Infrastructure as Code** | Terraform is source of truth | Reproducible deployments |
| **Automated Tests** | Unit, integration, end-to-end | Catch bugs before production |
| **CI/CD Pipeline** | Automatic testing & deployment | Faster, safer releases |
| **Documentation** | API docs, architecture docs | New developers can onboard |
| **Dependency Management** | Pinned versions & hashes | Reproducible builds |

### 5.7 Cost Optimization

| Requirement | Target | Why |
|---|---|---|
| **Free Tier Usage** | Use free tier services when possible | Keep costs low during startup |
| **Pay-Per-Use** | Only pay for what you use | No $1000/month base cost |
| **Regional** | Deploy to us-east-1 | Cheapest AWS region |
| **Reserved Capacity** | No unnecessary persistent resources | Minimize costs |

---

## 6. Tenant Requirements

### What is a Tenant?
In multi-tenant SaaS, a **tenant** is an independent customer with isolated data.

Example: Coffee Corner is one tenant, Tech Haven is another tenant.

### 6.1 Tenant Data Isolation

| Requirement | Implementation | Why |
|---|---|---|
| **Every user has tenant_id** | Cognito custom attribute | Know which store this user belongs to |
| **Every API enforces tenant_id** | Middleware validates JWT | Prevent accessing other tenants' data |
| **Database rows include tenant_id** | Foreign key constraint | Can't query data from wrong tenant |
| **S3 objects organized by tenant** | `/tenant-{id}/` prefix | Can't read other tenants' files |
| **DynamoDB entries tagged with tenant** | Partition key includes tenant_id | Fast lookups, isolation |

### 6.2 Tenant Configuration

| Feature | Storage | Why |
|---|---|---|
| **Store Settings** | DynamoDB | Fast, semi-structured data |
| **Feature Flags** | DynamoDB | Enable/disable features per tenant |
| **Webhook URLs** | DynamoDB | Each tenant configures own integrations |
| **Custom Branding** | S3 | Store logo, colors, fonts |

### 6.3 Multi-Tenancy Pricing

For future monetization:

| Tier | Price | Limits | Who |
|---|---|---|---|
| **Starter** | Free | 100 products, 1 staff user | Individual sellers |
| **Professional** | $29/month | 10k products, 5 staff users | Growing stores |
| **Enterprise** | Custom | Unlimited, custom integrations | Large retailers |

This design enables:
- **Usage-based billing:** Pay per API calls, storage, webhooks
- **Feature gating:** Different tiers have different features
- **Upgrade path:** Starter → Professional → Enterprise

---

## 7. Security Requirements

### 7.1 Authentication Security

- [ ] Passwords hashed (Cognito handles this)
- [ ] MFA support (optional but available)
- [ ] JWT tokens expire (default 1 hour)
- [ ] Refresh token rotation (30 days)
- [ ] OIDC providers verified (Google, GitHub, Microsoft)

### 7.2 Authorization Security

- [ ] Every API call validates JWT
- [ ] Every database query includes tenant_id filter
- [ ] Roles checked before action (can't create order without permission)
- [ ] Super admin must approve new tenants
- [ ] Audit log tracks permission changes

### 7.3 Data Security

- [ ] Database encrypted at rest (RDS encryption)
- [ ] S3 objects encrypted (SSE-S3)
- [ ] TLS for all traffic (HTTPS)
- [ ] Secrets never committed to git
- [ ] API keys stored in Secrets Manager
- [ ] Database credentials rotated quarterly

### 7.4 API Security

- [ ] Rate limiting (prevent DDoS)
- [ ] Input validation (Pydantic)
- [ ] SQL injection prevention (SQLAlchemy)
- [ ] CORS properly configured (not `*`)
- [ ] API versioning (/v1/products)

### 7.5 Infrastructure Security

- [ ] Lambda runs in VPC with private subnets
- [ ] RDS not publicly accessible
- [ ] S3 bucket public access blocked
- [ ] IAM policies follow least privilege
- [ ] No SSH access to servers (serverless)
- [ ] No hardcoded credentials anywhere

### 7.6 Webhook Security

- [ ] Webhook payloads signed with HMAC
- [ ] Tenant can verify signature
- [ ] Failed webhooks stored (not discarded)
- [ ] Retry logic with exponential backoff
- [ ] Webhook logs stored in DynamoDB

---

## 8. AWS Service Selection & Rationale

### Why These AWS Services?

| Service | Purpose | Why Not Alternatives |
|---|---|---|
| **API Gateway** | REST endpoint | Instead of EC2: serverless, auto-scaling, cheaper |
| **Lambda** | Application code | Instead of EC2: pay-per-request, auto-scales, no ops |
| **Cognito** | Authentication | Instead of Auth0: AWS-native, free tier generous, built-in OIDC |
| **DynamoDB** | Fast NoSQL storage | Instead of Firestore: AWS-native, fast, good for semi-structured data |
| **RDS PostgreSQL** | Relational data | Instead of DynamoDB: need ACID transactions for orders/payments |
| **S3** | File storage | Only AWS option for object storage at scale |
| **Secrets Manager** | Secrets | Centralized, rotation, audit logs |
| **CloudWatch** | Logging | Integrated with Lambda, structured JSON |
| **IAM** | Access control | Only security framework in AWS |

### Free Tier Compatibility

| Service | Free Tier | Impact |
|---|---|---|
| **API Gateway** | 1M requests/month free | Enough for startup |
| **Lambda** | 1M invocations/month free | Enough for startup |
| **Cognito** | 50k MAU free | Enough for startup |
| **DynamoDB** | 25 GB free | Enough for startup |
| **RDS** | 750 hours/month free (single-AZ) | 1 month of continuous DB |
| **S3** | 5 GB storage free | Enough for startup |
| **CloudWatch** | 5 GB logs free | Enough for startup |

**Result:** Platform runs **free** for small scale, scales with usage.

---

## 9. Success Criteria

### Phase 1 Success (This Document)
- ✅ Business problem clearly defined
- ✅ User personas documented
- ✅ Functional requirements complete
- ✅ Non-functional requirements realistic
- ✅ Security requirements comprehensive
- ✅ AWS service choices justified

### Overall Project Success
- [ ] All 3 sample stores work independently
- [ ] Tenant isolation verified (security test)
- [ ] Orders → Webhooks → External system work end-to-end
- [ ] Costs < $20/month during development
- [ ] Automated tests cover critical flows
- [ ] Documentation complete (README, API docs, ADRs)
- [ ] Deployment automated via GitHub Actions
- [ ] Zero manual AWS console clicks after Day 1

---

## 10. Learning Outcomes for Engineer

After this project, you will understand:

### AWS Concepts
- ✅ How multi-tenant systems work in cloud (tenant isolation)
- ✅ Serverless architecture (Lambda, API Gateway)
- ✅ Authentication at scale (Cognito, JWT, OIDC)
- ✅ Event-driven architecture (webhooks, async processing)
- ✅ NoSQL databases (DynamoDB design patterns)
- ✅ Relational databases on cloud (RDS, migrations)
- ✅ Infrastructure as Code (Terraform)
- ✅ CI/CD automation (GitHub Actions)
- ✅ Security best practices (IAM, secrets, encryption)
- ✅ Monitoring production systems (CloudWatch)

### Architecture Patterns
- ✅ API Gateway → Lambda → Database pattern
- ✅ Repository pattern (DynamoDB, RDS access layers)
- ✅ Middleware for cross-cutting concerns (tenant ID, logging)
- ✅ Event-driven integration (webhooks)
- ✅ OIDC integration pattern
- ✅ Tenant isolation patterns
- ✅ Error handling in distributed systems
- ✅ Retry logic & idempotency

### Engineering Practices
- ✅ Dependency management & hashing (reproducible builds)
- ✅ Docker best practices (immutable images, multi-stage)
- ✅ Testing strategy (unit, integration, end-to-end)
- ✅ Structured logging & debugging
- ✅ Database migrations (Alembic)
- ✅ Terraform module organization
- ✅ GitHub Actions automation
- ✅ ADR (Architecture Decision Records)

---

## 11. Appendix: Tenant Data Model

### Coffee Corner Store
- **Store ID:** coffee-corner-001
- **Owner:** Sarah (coffee.admin@test.com)
- **Users:** 3 (admin, manager, staff)
- **Products:** 15 (espresso, latte, pastries, etc.)
- **Customers:** 50+
- **Order Status:** Last 30 days = 500 orders
- **Webhook:** Integrate with Square POS system
- **Feature Flags:** Enable "pre-orders" next month

### Tech Haven Store
- **Store ID:** tech-haven-001
- **Owner:** Mike (tech.admin@test.com)
- **Users:** 5 (admin, 2 managers, 2 staff)
- **Products:** 200 (laptops, phones, accessories)
- **Customers:** 500+
- **Order Status:** Last 30 days = 1000+ orders
- **Webhook:** Integrate with Shopify for sync
- **Feature Flags:** Enable "loyalty rewards" next month

### Pet Paradise Store
- **Store ID:** pet-paradise-001
- **Owner:** Alex (pet.admin@test.com)
- **Users:** 2 (admin, staff)
- **Products:** 50 (food, toys, supplies)
- **Customers:** 150
- **Order Status:** Last 30 days = 250 orders
- **Webhook:** Integrate with Etsy for sync
- **Feature Flags:** Standard features

---

## Document Status

**Created:** 2026-08-05  
**Phase:** 1 of 9 (BMAD)  
**Status:** ✅ COMPLETE - Ready for Phase 2  
**Next:** BMAD_ARCHITECTURE_SPEC.md (Phase 2)

---

**BMAD Phase 1 is COMPLETE.**

### Summary of What Was Defined:
- ✅ Business problem: Multi-tenant SaaS e-commerce platform
- ✅ User personas: Sarah (non-tech), Mike (technical), Alex (admin)
- ✅ Functional requirements: Auth, products, orders, webhooks, integrations
- ✅ Non-functional requirements: Performance, security, scalability, compliance
- ✅ Tenant isolation model: How multi-tenancy works
- ✅ AWS service selection: Justified every choice
- ✅ Free tier strategy: Costs low during startup
- ✅ Success criteria: How we know it worked

### AWS Concepts Introduced:
- Multi-tenant architecture (isolation requirement)
- Serverless model (Lambda, API Gateway)
- Cloud-native services (Cognito, DynamoDB, RDS)
- Infrastructure as Code (Terraform)
- Event-driven architecture (webhooks)

### Key Learning Points:
1. **Multi-tenancy is a business model**, not just a technical feature
2. **Tenant isolation is mandatory**—built into every layer
3. **AWS free tier scales**—can launch free, pay as you grow
4. **Serverless = no ops**—Lambda scales automatically
5. **OIDC = modern auth**—users login via Google, not passwords

---

### Ready to Proceed?

This document defines the **WHAT** (requirements).

Next phase will define the **HOW** (architecture, diagrams, flows).

**Reply "Continue" to proceed to BMAD Phase 2: Architecture Specification.**
