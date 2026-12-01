# Contributing to WhatsApp Payment Reminder Tool

## Development Setup

1. **Fork the repository** and clone your fork
2. **Create a feature branch** from `main`:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Set up environment**:
   ```bash
   cp .env.example .env
   # Fill in your WhatsApp Cloud API credentials (or leave mock mode)
   ```
5. **Initialize database**:
   ```bash
   flask db upgrade  # or: alembic upgrade head
   ```
6. **Run the app**:
   ```bash
   flask run --host=0.0.0.0 --port=5000
   ```

## Code Style

- Follow PEP 8 (enforced by flake8 in CI)
- Use type hints where practical
- Docstrings for all public functions/methods
- Keep functions focused and small (single responsibility)
- All SQL queries use parameterized queries ORM (no raw SQL strings)

## Adding New Features

1. **Update the threat model** if the feature introduces new data or attack surfaces
2. **Add appropriate validation** (phone format, CSV limits, template variables)
3. **Write tests** (unit + integration) before or alongside the feature
4. **Add API documentation** in the appropriate blueprint file
5. **Update ARCHITECTURE.md** if the data model changes significantly
6. **Update THREAT_MODEL.md** if new security considerations arise

## Pull Request Process

1. **Ensure all tests pass**: `pytest --cov=app --cov-report=term-missing`
2. **Run linting**: `flake8 . --count --show-statistics --select=E9,F63,F7,F82`
3. **Run security scan**: `bandit -r app/`
4. **Update CHANGELOG.md** under "Unreleased" heading with your changes
5. **Fill PR template** (if configured) or describe:
   - What does this PR do?
   - How do you test it?
   - Any security considerations?
   - Screenshots (if UI changes)

## Branch Naming Conventions

- `feature/brief-description` — new functionality
- `bug/issue-number` — bug fixes
- `docs/update-guidance` — documentation only
- `hotfix/production-issue` — critical production fixes

## Release Process

1. Version bump in `app/__init__.py` or dedicated version file
2. Add entry to `CHANGELOG.md` under new version heading
3. Create release branch: `release/v1.0.0`
4. Tag release: `git tag v1.0.0`
5. Merge to `main` and push tags
6. Deploy to production after manual approval

## Questions or Issues?

- Open an issue on GitHub for bug reports or feature requests
- Discuss design decisions in PRs before coding
- Follow the [OWASP guidelines](#owasp-top-10-coverage) in all code
