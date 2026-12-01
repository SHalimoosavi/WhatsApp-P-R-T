# Threat Model: WhatsApp Payment Reminder Tool (WhatsApp-P-R-T)

## Overview
This document covers the threat model for the WhatsApp Payment Reminder Tool, a web application for Indian micro-businesses (freelancers, wholesalers, service shops) to manage collections and send payment reminders via WhatsApp.

**Status**: DRAFT — this is a living document that will be updated as the application evolves.

---

## OWASP Top 10 Coverage

| OWASP Category | Risk | Mitigation |
|---|---|---|
| **A01:2021 — Broken Access Control** | Users may access data belonging to other tenants | Multi-tenant data isolation; role-based access; all API endpoints verify tenant ownership; no admin bypass |
| **A02:2021 — Cryptographic Failures** | Data exposure in transit/storage | HTTPS/TLS 1.3+ for all communications; password hashing with Argon2id; WhatsApp API tokens stored in environment with `umask 077` |
| **A03:2021 — Injection** | SQL injection, CSV injection, XSS | Parameterized queries/ORM; CSV parsing with strict escaping; template output escaping; UPI link parameters validated |
| **A04:2021 — Insecure Design** | Missing threat modeling, insufficient validation | Threat model documented; input validation on all user inputs; CSV row/column limits; template sandboxing |
| **A05:2021 — Security Misconfiguration** | Default credentials, unnecessary features | Secure defaults; all secrets from environment; minimal Docker surface; feature flags for admin endpoints |
| **A06:2021 — Vulnerable and Outdated Components** | Dependencies with known CVEs | Regular dependency audits (GitHub Dependabot); pinned versions in `requirements.txt`; `pip-audit` in CI |
| **A07:2021 — Identification and Authentication Failures** | Weak auth, session hijacking | Email/magic-link auth with time-limited tokens; `HttpOnly`, `Secure`, `SameSite=Strict` cookies; rate-limited login attempts |
| **A08:2021 — Software and Data Integrity Failures** | CSV/Template injection, unauthorized WhatsApp messages | Signed CSV imports; template engine sandboxing; message log auditing; WhatsApp API sender ID verification |
| **A09:2021 — Security Logging and Monitoring Failures** | No audit trail, undetected compromise | Structured message log; failed attempt tracking; breach detection via rate-limit alerts; retention policy |
| **A10:2021 — Server-Side Request Forgery** | Internal system access via SSRF | URL validation for WhatsApp callback endpoints; no user-controlled redirects to external hosts; allowlist-based URL permitting |

---

## Secrets Handling

### What Is Secret
- WhatsApp Cloud API `access_token`
- WhatsApp Cloud API `phone_number_id`
- Razorpay API keys (stubbed but configured same way)
- Database connection strings
- Encryption keys for PII at rest
- JWT signing keys for auth tokens

### How Secrets Are Managed
1. **Never** committed to version control
2. Stored in `.env` file at project root (git-ignored)
3. In production, sourced from environment or secret manager (AWS Secrets Manager, GCP Secret Manager, or HashiCorp Vault)
4. `.env.example` provides structure without values
5. All scripts set `umask 077` before writing temp files containing secrets
6. `read -rs` for interactive secret entry; never pass secrets as command arguments

### .env.example
```env
# Application
FLASK_ENV=production
SECRET_KEY=change-this-to-a-proper-argon2id-generated-key

# WhatsApp Cloud API
WHATSAPP_ACCESS_TOKEN=your-whatsapp-access-token-here
WHATSAPP_PHONE_NUMBER_ID=your-phone-number-id-here

# Optional: Razorpay (stub)
RAZORPAY_KEY_ID=rzp_test_your_key_id
RAZORPAY_KEY_SECRET=rzp_test_your_key_secret

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/wprt_db

# Server
HOST=0.0.0.0
PORT=5000
```

### Secret Scanning in CI
- `detect-secrets` or `gitleaks` runs on every push/PR
- Fail the build if any secret patterns detected in new code
- `bandit` for Python security issues

---

## Rate Limiting

### Per-Endpoint Limits
| Endpoint | Limit | Window |
|---|---|---|
| `/auth/login` | 5 attempts | 15 minutes |
| `/auth/magic-link` | 3 requests | 10 minutes |
| `/reminders/send` | 2 requests | 1 minute per user |
| `/api/customers` | 30 requests | 1 minute |
| `/api/dues` | 30 requests | 1 minute |

### Implementation
- Token bucket algorithm per IP/user
- Redis-backed for distributed deployments
- `429 Too Many Requests` with `Retry-After` header
- Log all rate-limit events to message log

### India DPDP Act Considerations
- **Consent**: Reminders only sent to users who have opted-in for WhatsApp communication
- **Data minimisation**: Collect only what's needed for collections (name, phone, amount, due date)
- **Right to withdraw**: Easy opt-out mechanism in every message and in user profile
- **Audit trail**: Log who sent what message, when, and to whom — available for user inspection
- **Storage limitation**: PII not retained longer than necessary for collections purpose
- **Processor obligations**: Third-party processors (WhatsApp, Razorpay) must have comparable data protection

### Consent Mechanism
1. User explicitly opts-in when adding a customer/dues record
2. Opt-in recorded with timestamp and consent version
3. Every WhatsApp message includes "Reply STOP to opt-out"
4. Opt-out flag sets on user profile; no further messages sent
5. Records of consent retained for legal compliance period

---

## CSRF Protection

### Strategy: Double Submit Cookie Pattern
- CSRF token in hidden form fields and as request header
- Token validated on state-changing requests
- **Exempt**: GET requests, API calls using bearer tokens (stateless)

### Implementation (Flask/WTF)
```python
# Generated per session, validated on POST/PUT/DELETE
WTForms CSRFProtect with session-bound tokens
```

### SameSite Cookie Policy
- `SameSite=Strict` for session cookies
- `SameSite=Lax` acceptable if cross-site navigation needed
- Never `SameSite=None` without `Secure` flag

---

## Input Validation

### All User Inputs Validated
| Input Type | Validation Rules |
|---|---|
| **Email** | RFC 5322 format; lowercased on normalize |
| **Phone (Indian)** | E.164 format: `+91` followed by 10 digits |
| **Amount** | Positive decimal; max 2 decimals; ₹ symbol optional |
| **CSV** | Max 1000 rows; max 50 columns; header whitelist; type coercion checks |
| **Template** | Whitelist of allowed variables: `{name}`, `{amount}`, `{due_date}`, `{upi_link}` |
| **URL** | Must match `upi://pay` or approved UPI pattern; no external hosts |

### CSV Import Validation
```python
# Rejected: rows with missing required fields
# Rejected: amounts with ₹/₹ symbols in unexpected positions
# Rejected: phone numbers without +91 country code (or auto-add)
# Rejected: due dates in past (warn, don't reject)
# Warning: duplicate customer names (inform user)
```

### XSS Prevention
- All template output escaped with `htmljinja2` or equivalent
- No raw HTML in user-supplied template text
- UPI links sanitized to approved pattern only

---

## PII Minimisation

### Data Collected (Minimum Necessary)
1. **Name** (optional — user chooses how much to collect)
2. **Phone number** (Indian format, +91)
3. **Amount owed** (decimal, currency)
4. **Due date** (date only, no time unless business needs it)
5. **Opt-in consent** (boolean, recorded)
6. **Payment status** (tracked, not PII)

### What We Do NOT Store
- No full transaction history beyond payment status
- No chat logs or message content beyond the template
- No IP addresses retained long-term (max 30 days for abuse detection)
- No Aadhaar, PAN, or other government ID numbers

### Data Retention
- Active customers: until marked paid or 2 years after last activity
- Message log: 90 days (minimum for audit, then purge)
- Consent records: 2 years after opt-out or project end
- Anonymous aggregates: may be retained indefinitely for business analytics (opt-out available)

---

## India DPDP Act (2023) Considerations

### Key Requirements Mapped to App Controls

| DPDP Principle | App Implementation |
|---|---|
| **Consent** | Explicit opt-in for WhatsApp reminders; easy opt-out |
| **Data Principal Rights** | User can view/export/delete their data; consent withdrawal |
| **Purpose Limitation** | Data only for collections purpose; not repurposed for marketing |
| **Storage Limitation** | Automatic cleanup after retention periods |
| **Security Safeguards** | TLS, hashing, access controls, audit logs |
| ** breach Notification** | 60-day notification window if breach affects >100 data principals |
| **Age Verification** | Not applicable (B2B micro-businesses) |
| **Valid Use** | Reminders for genuine dues; no harassment or excessive frequency |

### Offences to Avoid
- Sending messages without valid consent
- Continuing messages after opt-out request
- Collecting data beyond what's needed for the stated purpose
- Inadequate security leading to PII exposure
- No proper audit trail for data access/transfers

---

## Security Requirements Checklist

- [ ] Multi-tenant data isolation verified
- [ ] All secrets in `.env`, never in code
- [ ] TLS everywhere (HTTPS)
- [ ] Password hashing: Argon2id
- [ ] Input validation on all user inputs
- [ ] Rate limiting on auth and message sending
- [ ] CSRF tokens on state-changing forms
- [ ] XSS escaping on all template output
- [ ] CSV import with row/column limits and validation
- [ ] Opt-in/opt-out mechanism for WhatsApp messages
- [ ] Message audit log with timestamps
- [ ] Dependency audit in CI
- [ ] Secret scanning in CI
- [ ] Rate-limit events logged
- [ ] DPDP Act compliance documented
- [ ] No hardcoded credentials anywhere
- [ ] Regular dependency updates via Dependabot

---

## Trust Boundaries

1. **User → Browser → Application**: HTTPS, input validation
2. **Application → Database**: Parameterized queries, least-privilege DB user
3. **Application → WhatsApp API**: Signed requests, token validation, message log
4. **Application → Payment Gateway**: Tokenized payments, no raw card data stored
5. **Application → User Browser**: SameSite cookies, CSRF protection
6. **External → Application**: Rate limiting, WAF rules, URL allowlisting

---

## Revision History

| Date | Version | Changes |
|---|---|---|
| 2026-12-01 | 0.1 | Initial draft — OWASP Top 10, secrets, rate limiting, CSRF, input validation, DPDP Act, PII minimisation |
| TBD | 0.2 | — |
| TBD | 1.0 | — |

---