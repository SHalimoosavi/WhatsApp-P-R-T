# Security Guidelines: WhatsApp Payment Reminder Tool

## General Rules

- **Never commit credentials** — no API keys, tokens, passwords, or secret values in code or git history
- **Use environment variables** for all secrets (`.env` file, never checked in)
- **Set `umask 077`** before writing any temporary files that may contain secrets
- **Report suspected secrets exposure** immediately: rotate keys, revoke tokens, update documentation

## Credential Safety

| Secret Type | Storage Method | Rotation Policy |
|---|---|---|
| WhatsApp Access Token | `WHATSAPP_ACCESS_TOKEN` env var | Every 90 days or upon suspicion |
| WhatsApp Phone Number ID | `WHATSAPP_PHONE_NUMBER_ID` env var | Every 90 days or upon suspicion |
| Database Password | `DATABASE_URL` env var | Every 180 days |
| SECRET_KEY | `SECRET_KEY` env var | Every 90 days |
| MAIL_PASSWORD | `MAIL_PASSWORD` env var | Every 90 days |

## Secrets in Code — PROHIBITED

- No `print()`, `echo`, `console.log`, or similar display commands against tokens
- No hardcoded values in source files
- No `.env` checked into version control
- No `cat`/`grep`/`echo` against credential variables

## Presence Check Only

To check if a token is set (without displaying its value):

```bash
[ -n "${WHATSAPP_ACCESS_TOKEN:-}" ] && echo SET || echo UNSET
```

## Reporting Secrets Leaks

If you suspect a credential has been exposed:

1. **Revoke/rotate the credential** in the issuing dashboard (WhatsApp Business, etc.)
2. **Update the environment variable** with the new value
3. **Redeploy the application**
4. **Audit the message log** for any sent messages with the exposed scope
5. **Add to CHANGELOG** under "Security" heading

## DPDP Act Compliance Reminders

- Obtain explicit opt-in before sending WhatsApp reminders
- Provide easy opt-out ("Reply STOP to opt-out" in every message)
- Do not retain PII longer than necessary (90-day message log retention)
- Maintain audit trail of consent and message sending
- Report any breach affecting >100 data principals within 60 days

## Code Review Checklist

Before merging any PR, verify:

- [ ] No new secrets added to source code
- [ ] All secrets sourced from environment variables
- [ ] Input validation present on all user endpoints
- [ ] Rate limiting appropriate for the endpoint
- [ ] XSS escaping on all template output
- [ ] CSRF tokens on state-changing forms
- [ ] Multi-tenant data isolation verified
- [ ] Consent records updated for WhatsApp communications
- [ ] Message log entries complete with timestamps
- [ ] Dependencies updated (no known CVEs)
- [ ] Secret scanning passed (detect-secrets/gitleaks)
ENVEOF
echo "SECURITY.md done"