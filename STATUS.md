# Status: WhatsApp Payment Reminder Tool (WhatsApp-P-R-T)

## Phase 1: Foundation ✅ COMPLETE
- [x] Project scaffolding (app/, tests/, scripts/)
- [x] Threat model (docs/THREAT_MODEL.md) — OWASP Top 10, secrets, rate limiting, CSRF, input validation, PII minimisation, DPDP Act
- [x] Architecture document (docs/ARCHITECTURE.md) — tech stack, data model, API spec, deployment
- [x] Configuration (config.py, requirements.txt, .env.example)
- [x] LICENSE (MIT)
- [x] SECURITY.md — credential safety, DPDP compliance, secrets handling
- [x] CONTRIBUTING.md — development workflow, branch naming, PR process
- [x] CHANGELOG.md — initial entry

## Phase 2: Core Features 🟡 IN PROGRESS
- [x] Authentication (email magic links) — app/auth.py
- [x] Customer CRUD + CSV import — app/customers.py with strict validation
- [x] Dues management — app/dues.py (create, mark-as-paid)
- [x] Reminder scheduling — app/reminders.py (3d before, on due, +3/+7 overdue)
- [x] WhatsApp sending adapter — app/reminders.py (Mock + Production interfaces)
- [x] Message log — db.py model + logging in reminders
- [x] Dashboard — app/dashboard.py (outstanding, recovered, overdue)
- [x] UPI link generation — app/dues.py

## Phase 3: Testing & CI 🔄 PENDING
- [ ] Unit tests completion (auth, customers, dues started)
- [ ] Integration tests (full flow end-to-end)
- [ ] CI pipeline verification (lint, tests, audit, secret scan)
- [ ] Dependency vulnerability scanning

## Phase 4: Polish & Deploy 📋 PLANNED
- [ ] Full UI templates (Flask/Jinja2)
- [ ] Database migration scripts (alembic)
- [ ] Production Docker configuration
- [ ] Let's Encrypt SSL setup guide
- [ ] User documentation expansion
- [ ] Price page (₹299/month pilot plan placeholder)

## Known Gaps & Limitations ⚠️

| Area | Status | Notes |
|---|---|---|
| **WhatsApp Cloud API** | Mock only | Production integration requires WhatsApp Business API access; mock used by default for tests |
| **Database** | SQLite default | PostgreSQL recommended for production; SQLite used for local dev/testing |
| **CSV Import** | Basic validation | No advanced CSV features (formulas, merged cells); row/column limits enforced |
| **Reminder Scheduling** | Server-initiated | No background worker for auto-scheduling; `POST /reminders/send-now` triggers manually |
| **Opt-out Tracking** | Recorded | No automatic suppression of future messages beyond opt-in flag check |
| **DPDP Act** | Documented | No legal review; compliance documented per best practices for Indian micro-businesses |
| **Rate Limiting** | Config present | Not fully integrated into Flask-limit extensions; config values defined |
| **XSS Escaping** | Template pattern | Verify all `{{ variable }}` in templates are properly escaped at render time |
| **Multi-tenant isolation** | Code structure | Needs actual tenant_id filtering verified in each endpoint's DB queries |

## What Works
- Project scaffolding and documentation
- Threat model and architecture
- Authentication flow structure
- Customer CRUD with CSV import (validation logic)
- Dues management with mark-as-paid
- Reminder scheduling logic
- Message log creation
- Dashboard data aggregation
- Docker configuration
- CI pipeline skeleton

## What's Untested
- Full end-to-end workflow (auth → customer → dues → reminder → WhatsApp)
- Production WhatsApp Cloud API integration
- PostgreSQL deployment (vs SQLite)
- Rate limiting under load
- DPDP Act legal compliance verification
- Cross-browser UI rendering

## Next Steps (Priority Order)
1. Add integration tests for complete user flows
2. Test with Flask test client to verify session persistence
3. Set up PostgreSQL for integration testing
4. Verify CSV import edge cases
5. Add unit tests for reminder scheduling logic
6. Create production-ready docs for VPS deployment
