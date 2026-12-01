# Architecture: WhatsApp Payment Reminder Tool (WhatsApp-P-R-T)

## Project Overview

**WhatsApp-P-R-T** is a web application for Indian micro-businesses (freelancers, wholesalers, service shops) to manage collections and send payment reminders via WhatsApp. It is a collections layer, not an invoicing app.

## Tech Stack Justification

| Component | Choice | Reasoning |
|---|---|---|
| **Framework** | Python 3.12 + Flask | Simple, readable, batteries-included; good for SME tools; minimal dependencies; easy to audit |
| **Database** | PostgreSQL 15+ with Prisma ORM | Strong JSONB support for flexible template storage; proven security; widely hosted on small VPS; pgvector not needed |
| **Template Engine** | Jinja2 with sandbox | Widely used, sandbox available; template whitelisting for `{name}`, `{amount}`, `{due_date}`, `{upi_link}` |
| **Authentication** | Email magic links + Argon2id hashing | No passwords stored in plaintext; user-friendly; works well for SME onboarding |
| **WhatsApp Integration** | WhatsApp Cloud API via FreeLLMAPI gateway | Uses existing gateway infrastructure; mock provider for tests; dry-run mode |
| **Deployment** | Docker + single small VPS | One-command deploy; consistent environments; resource efficient for SME scale |
| **Queue** | Redis + RQ (Redis Queue) | Reliable delayed jobs for reminder scheduling; proven pattern; easy to add |
| **CSV Processing** | Python csv module + validation | Strict validation; row/column limits; no external libraries needed |

### Why This Stack for Indian Micro-Businesses?

1. **Low resource footprint** — runs well on a 1GB RAM VPS (₹500/month)
2. **Python ecosystem** — many Indian developers familiar; easy to find help
3. **PostgreSQL** — reliable, widely supported Indian hosting providers
4. **Docker** — consistent across Termux/Kali/proot environments the target users may use
5. **No JavaScript fatigue** — Flask templates handle UI; minimal frontend complexity

## Directory Layout

```
whatsapp-p-r-t/
├── app/                    # Application source code
│   ├── __init__.py
│   ├── auth.py            # Email magic link auth
│   ├── customers.py       # CRUD + CSV import
│   ├── dues.py            # Dues management + mark-paid
│   ├── reminders.py       # Scheduler + WhatsApp sending
│   ├── templates.py       # Message templates EN/HI
│   └── dashboard.py       # Outstanding/recovered amounts
├── db/                     # Database migrations and schema
├── tests/                  # Unit and integration tests
├── scripts/                # Helper scripts (CSV validation, etc.)
├── .env.example           # Environment variables (no values)
├── .env                   # Local overrides (git-ignored)
├── requirements.txt       # Pinned dependencies
├── pyproject.toml         # Build config, poetry optional
├── Dockerfile             # Production deployment
├── docker-compose.yml     # Local dev stack (PostgreSQL + Redis)
├── docs/
│   ├── ARCHITECTURE.md    # This file
│   ├── THREAT_MODEL.md    # Security threat model
│   ├── SECURITY.md        # Security guidelines
│   ├── README.md          # Install/configure/run/deploy
│   ├── CONTRIBUTING.md    # How to contribute
│   ├── LICENSE            # MIT (chosen)
│   └── CHANGELOG.md       # Version history
├── tests/
│   ├── unit/
│   └── integration/
├── .github/workflows/
│   └── ci.yml             # CI: lint, test, audit, secret scan
└── README.md
```

## Data Model (PostgreSQL)

### Tables

#### `tenants` (multi-tenancy)
| Column | Type | Description |
|---|---|---|
| id | UUID (PK) | |
| name | VARCHAR(255) | Business name |
| owner_email | VARCHAR(255) | Primary account email |
| created_at | TIMESTAMP | |
| updated_at | TIMESTAMP | |

#### `customers`
| Column | Type | Description |
|---|---|---|
| id | UUID (PK) | |
| tenant_id | UUID (FK → tenants.id) | Multi-tenant isolation |
| name | VARCHAR(255) | Customer name |
| phone | VARCHAR(15) | Indian format: +91XXXXXXXXXX |
| email | VARCHAR(255) | Optional |
| opted_in_for_whatsapp | BOOLEAN | Consent flag |
| created_at | TIMESTAMP | |
| updated_at | TIMESTAMP | |

#### `dues`
| Column | Type | Description |
|---|---|---|
| id | UUID (PK) | |
| customer_id | UUID (FK → customers.id) | |
| tenant_id | UUID (FK → tenants.id) | Denormalized for queries |
| amount | DECIMAL(12,2) | Rupees owed |
| due_date | DATE | |
| status | ENUM('pending', 'paid', 'write_off') | |
| created_at | TIMESTAMP | |
| paid_at | TIMESTAMP | Nullable |

#### `message_log`
| Column | Type | Description |
|---|---|---|
| id | UUID (PK) | |
| tenant_id | UUID (FK → tenants.id) | |
| customer_id | UUID (FK → customers.id) | |
| message_template | VARCHAR(100) | 'reminder_3d', 'reminder_due', etc. |
| variables_used | JSONB | `{name, amount, due_date, upi_link}` |
| whatsapp_message_id | VARCHAR(255) | From WhatsApp API |
| status | ENUM('sent', 'delivered', 'read', 'failed') | |
| sent_at | TIMESTAMP | |
| created_at | TIMESTAMP | |

#### `consent_records`
| Column | Type | Description |
|---|---|---|
| id | UUID (PK) | |
| tenant_id | UUID (FK → tenants.id) | |
| customer_id | UUID (FK → customers.id) | |
| consented_at | TIMESTAMP | |
| consent_version | VARCHAR(50) | 'v1.0' for DPDP compliance |
| revoked_at | TIMESTAMP | Nullable if opted out |
| created_at | TIMESTAMP | |

### Indexes for Performance
- `idx_customers_tenant_id` — filter by tenant
- `idx_customers_phone` — lookup by phone
- `idx_dues_tenant_id_status` — outstanding queries
- `idx_dues_due_date` — overdue detection
- `idx_message_log_tenant_id` — audit queries
- `idx_consent_records_customer_id` — opt-out lookups

## API Design (REST)

### Auth Endpoints
- `POST /auth/request-magic-link` — sends magic link email
- `GET /auth/magic-link-verify?token=...` — verifies and logs in
- `GET /auth/me` — current user/tenant info

### Customer Endpoints
- `GET /customers` — list with pagination
- `POST /customers` — create
- `GET /customers/{id}` — show
- `PUT /customers/{id}` — update
- `POST /customers/import-csv` — CSV import with validation
- `POST /customers/{id}/mark-opt-in` — toggle consent
- `POST /customers/{id}/opt-out` — opt out

### Dues Endpoints
- `GET /dues` — list outstanding/overdue
- `POST /dues` — create (manual entry)
- `POST /dues/{id}/mark-paid` — mark as paid, update message log
- `GET /dues/{id}` — show

### Reminder Endpoints
- `POST /reminders/send-now` — send reminders for overdue dues (admin)
- `GET /reminders/schedule` — view scheduled reminders
- `GET /reminders/log` — message history

### Dashboard Endpoints
- `GET /dashboard` — outstanding, recovered, overdue list

## WhatsApp Integration Design

### Adapter Interface
```python
from abc import ABC, abstractmethod

class WhatsAppProvider(ABC):
    @abstractmethod
    def send_message(self, to_phone: str, template: str, variables: dict) -> dict:
        """Send a WhatsApp message. Returns API response."""
        pass

class ProductionWhatsAppProvider(WhatsAppProvider):
    """Real WhatsApp Cloud API provider."""
    
    def __init__(self, access_token: str, phone_number_id: str):
        self.access_token = access_token
        self.phone_number_id = phone_number_id
    
    def send_message(self, to_phone: str, template: str, variables: dict) -> dict:
        # Call WhatsApp Cloud API
        ...

class MockWhatsAppProvider(WhatsAppProvider):
    """Mock provider for tests and dry-run mode."""
    
    def send_message(self, to_phone: str, template: str, variables: dict) -> dict:
        # Log what would be sent, return mock response
        print(f"[MOCK] Would send to {to_phone}: template={template}, vars={variables}")
        return {"status": "mock_sent", "message_id": "mock-123"}
```

### Reminder Scheduling
| Trigger | Timing |
|---|---|
| 3 days before due | `due_date - 3 days` |
| On due date | `due_date` |
| +3 days overdue | `due_date + 3 days` (if still pending) |
| +7 days overdue | `due_date + 7 days` (if still pending) |

### Message Templates

**English Template:**
```
Hi {name}, this is a payment reminder for {business_name}. ₹{amount} is due on {due_date}. 
Pay now: {upi_link}
Reply STOP to opt-out.
```

**Hindi Template:**
```
नमस्ते {name}, {business_name} के लिए ₹{amount} {due_date} तक बकाया है। 
अभी भुगतान करें: {upi_link}
STOP reply करने से बंद करें।
```

### UPI Deep Link Format
```
upi://pay?pa={upi_id}&pn={business_name}&mc={amount}&cu=INR
```
- `pa`: UPI ID (payment address)
- `pn`: Payee name (business name)
- `mc`: Amount in rupees (no ₹ symbol in URL)
- `cu`: Currency (INR fixed)

### Opt-In / Opt-Out
1. Customer record has `opted_in_for_whatsapp` flag
2. Every message includes "Reply STOP to opt-out"
3. User can toggle opt-out via UI
4. No messages sent after opt-out
5. Consent record in DB with version tracking

## Security Architecture

### Defense in Depth Layers
1. **Network**: TLS 1.3+ everywhere; HSTS preload
2. **Application**: Input validation, parameterized queries, rate limiting
3. **Authentication**: Magic links with 1-hour expiry; `HttpOnly`, `Secure`, `SameSite=Strict` cookies
4. **Authorization**: Multi-tenant isolation — every endpoint checks `tenant_id` matches current user
5. **Input**: Whitelist-based validation; no blacklists
6. **Output**: XSS escaping on all template rendering
7. **Secrets**: Environment variables only; `umask 077` for temp files
8. **Audit**: Message log with immutable timestamps

### Rate Limiting (Per Tenant)
- Message sending: 2 messages/minute per customer
- CSV import: 1 import/minute per tenant
- Auth attempts: 5 failures/15min per IP
- Global ceiling: per-server limits via reverse proxy (nginx)

### DPDP Act Compliance Checklist
- [ ] Explicit consent recorded per customer
- [ ] Easy opt-out in every message and UI
- [ ] Data minimisation: only collect needed fields
- [ ] Purpose limitation: collections only, not marketing
- [ ] Storage limitation: automatic cleanup
- [ ] Security safeguards: TLS, hashing, access controls
- [ ] Audit trail: message log + consent records
- [ ] breach Notification: documented 60-day process if needed

## Deployment Architecture

### Single VPS Deployment (Recommended for SMEs)

```
[Internet]
     |
     v
[nginx Reverse Proxy]
     |
     v
[Application Container: Flask + Gunicorn]
     |
     v
[PostgreSQL Container]
     |
     v
[Redis Container]
```

### Docker Compose (Development)
```yaml
version: '3.8'
services:
  web:
    build: .
    command: gunicorn app:app -b 0.0.0.0:5000 --worker-tmpfs
    environment:
      - DATABASE_URL=postgresql://wprt_user:wprt_pass@db:5432/wprt_db
      - REDIS_URL=redis://redis:6379/0
      - WHATSAPP_ACCESS_TOKEN=${WHATSAPP_ACCESS_TOKEN}
      - WHATSAPP_PHONE_NUMBER_ID=${WHATSAPP_PHONE_NUMBER_ID}
    ports:
      - "5000:5000"
    depends_on:
      - db
      - redis
    restart: unless-stopped

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=wprt_db
      - POSTGRES_USER=wprt_user
      - POSTGRES_PASS=change_me
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    restart: unless-stopped

volumes:
  postgres_data:
```

### Production Hardening
- nginx as reverse proxy with SSL (Let's Encrypt via certbot)
- Gunicorn with 4 workers, worker tmpfs
- Health check endpoint: `GET /healthz`
- Security headers: HSTS, X-Content-Type-Options, X-Frame-Options
- Fail2ban for brute force protection

## CI/CD Pipeline

### GitHub Actions Workflow
```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install flake8 flake8-bandit flake8-pytest
      
      - name: Lint (flake8)
        run: flake8 . --count --show-statistics --select=E9,F63,F7,F82
      
      - name: Type check (myppy)
        run: mypy app/ --disallow-untyped-defs
      
      - name: Security (bandit)
        run: bandit -r app/
      
      - name: Test with pytest
        run: pytest --cov=app --cov-report=term-missing
      
      - name: Dependency audit
        run: |
          pip install pip-audit
          pip-audit --format=table
      
      - name: Secret scanning
        run: detect-secrets scan --baseline .detect-secrets-baseline

  # Deploy job (manual trigger)
  deploy:
    needs: quality
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: docker/login-action@v3
        with:
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_TOKEN }}
      
      - name: Build and push Docker image
        run: |
          docker build -t ${{ secrets.DOCKER_USERNAME }}/wprt:$(git rev-parse --short HEAD) .
          docker push ${{ secrets.DOCKER_USERNAME }}/wprt:$(git rev-parse --short HEAD)
      
      - name: Deploy to VPS
        run: |
          ssh ${{ secrets.VPS_USER }}@${{ secrets.VPS_HOST }} \
            "docker pull ${{ secrets.DOCKER_USERNAME }}/wprt:$(git rev-parse --short HEAD)" \
            "docker compose -f docker-compose.prod.yml up -d"
```

## What Works vs. Untested vs. Missing (Initial State)

| Category | Status |
|---|---|
| **Working** | Project scaffolding, threat model, architecture doc, data model design, API spec |
| **Untested** | WhatsApp Cloud API integration (mock works), CSV import validation, auth flow, reminder scheduling, dashboard UI |
| **Missing** | Full UI templates, database setup scripts, Docker production config, CI pipeline secrets, deployment scripts, user documentation |

---

## Revision History

| Date | Version | Changes |
|---|---|---|
| 2026-12-01 | 0.1 | Initial draft — tech stack selection, data model, API spec, WhatsApp design, security architecture, DPDP compliance, deployment, CI/CD |
| TBD | 0.2 | — |
| TBD | 1.0 | — |