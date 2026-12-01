# Changelog: WhatsApp Payment Reminder Tool

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project scaffolding
- Threat model (OWASP Top 10, DPDP Act, rate limiting, CSRF, input validation, PII minimisation)
- Architecture document (tech stack, data model, API spec, deployment)
- Authentication (email magic links with itsdangerous signed tokens)
- Customer CRUD with CSV import (strict validation, row/column limits, phone format)
- Dues management (create, mark-as-paid, overdue detection)
- Reminder scheduling (3 days before, on due date, +3/+7 days overdue)
- WhatsApp message sending (mock provider for tests, production adapter interface)
- Message log (audit trail with templates, variables, status)
- Dashboard (outstanding, recovered, overdue amounts with stats)
- UPI link generation for payment deep links
- Multi-tenant data isolation
- Consent management (opt-in/opt-out with DPDP compliance)
- Docker configuration (production-ready Dockerfile + docker-compose.yml)
- CI pipeline (lint, tests, dependency audit, secret scanning)
- Documentation (SECURITY.md, CONTRIBUTING.md, LICENSE MIT, ARCHITECTURE.md, THREAT_MODEL.md)

### Changed
- (None yet — initial release)

### Deprecated
- (None yet)

### Removed
- (None yet)

### Fixed
- (None yet)

### Security
- (None yet — see THREAT_MODEL.md for threat analysis)

## [0.1.0] - 2026-12-01

### Added
- Initial project scaffolding
- Threat model (OWASP Top 10, DPDP Act, rate limiting, CSRF, input validation, PII minimisation)
- Architecture document (tech stack, data model, API spec, deployment)
- Authentication (email magic links with itsdangerous signed tokens)
- Customer CRUD with CSV import (strict validation, row/column limits, phone format)
- Dues management (create, mark-as-paid, overdue detection)
- Reminder scheduling (3 days before, on due date, +3/+7 days overdue)
- WhatsApp message sending (mock provider for tests, production adapter interface)
- Message log (audit trail with templates, variables, status)
- Dashboard (outstanding, recovered, overdue amounts with stats)
- UPI link generation for payment deep links
- Multi-tenant data isolation
- Consent management (opt-in/opt-out with DPDP compliance)
- Docker configuration (production-ready Dockerfile + docker-compose.yml)
- CI pipeline (lint, tests, dependency audit, secret scanning)
- Documentation (SECURITY.md, CONTRIBUTING.md, LICENSE MIT, ARCHITECTURE.md, THREAT_MODEL.md)
