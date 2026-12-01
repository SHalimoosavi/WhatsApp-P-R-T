# Contribution guide

This guide explains how to make focused, reviewable contributions to Claude Code Termux. It complements the short [contributor checklist](../CONTRIBUTING.md).

**Community project, not affiliated with Anthropic.**

## Project principles

1. **Evidence over assumption.** Separate source inspection, automated checks, owner-reported observations, and device-tested results. Do not turn one device's result into a universal claim.
2. **Consent before live gateway requests.** Explain the exact requests and possible quota impact before any live verification. Local mock tests are not live provider tests.
3. **No model or provider recommendations.** Do not rank, select, or recommend providers or models.
4. **No capacity promises.** Never promise free, unlimited, or guaranteed capacity, uptime, quotas, or availability.
5. **Credentials are presence-only.** Report secrets and credential variables as `SET` or `UNSET`; never print or request their values.
6. **Safe pasted shell blocks.** A pasted shell block must not call `exit` in the user's interactive shell. If early termination is needed, isolate the block in a child Bash process (for example, `bash <<'EOF'`) or use guarded conditionals that print an error and do not exit the parent shell.
7. **No fabricated evidence.** Mark unperformed checks `NOT RUN`, `UNTESTED`, or `UNVERIFIED` as appropriate. Screenshots and logs must be genuine and reviewed for private data.

## Repository layout

| Path | Purpose |
|---|---|
| `README.md` | Project overview and quick start |
| `SECURITY.md` | Private vulnerability-reporting policy |
| `CONTRIBUTING.md` | Short contributor entry point |
| `CHANGELOG.md` | Unreleased and future release history |
| `docs/` | Installation, architecture, verification, security, device validation, and contribution guidance |
| `skills/claude-code-termux/SKILL.md` | Claude Code skill entry point |
| `skills/claude-code-termux/references/` | Detailed Termux, Kali, Claude Code, gateway, credential, GitHub CLI, and troubleshooting references |
| `scripts/preflight.sh` | Local environment and command preflight |
| `scripts/verify-installation.sh` | Installation and gateway verification |
| `scripts/diagnose.sh` | Environment and gateway diagnostic summary |
| `scripts/test-gateway.sh` | Local mock-based gateway regression suite |
| `scripts/lib/` | Shared shell and Python helpers |
| `scripts/fixtures/` | Synthetic fixtures and local mock server |
| `scripts/lint_assets.py` | SVG policy linter |
| `.github/workflows/shell-quality.yml` | CI quality checks |
| `assets/` | Light, dark, animated, and static SVG diagrams |

The gateway is a separate upstream project; it is not vendored here.

## Local checks

Run checks from the repository root. They do not require live provider credentials or a running gateway. The gateway regression suite uses a local loopback mock server.

Use the same block in Termux and Kali, in the matching environment. It runs in a child Bash process so `set -e` cannot close the interactive parent shell.

**[TERMUX]**

```bash
bash <<'EOF'
# [TERMUX]
set -e
find scripts -type f -name '*.sh' -exec bash -n {} +
if command -v shellcheck >/dev/null 2>&1; then
  find scripts -type f -name '*.sh' -exec shellcheck --severity=style {} +
else
  printf '%s\n' 'NOT RUN: ShellCheck is not installed'
fi
find scripts -type f -name '*.py' -exec python3 -m py_compile {} +
bash scripts/test-gateway.sh
python3 scripts/lint_assets.py assets
EOF
```

**[KALI LINUX]**

```bash
bash <<'EOF'
# [KALI LINUX]
set -e
find scripts -type f -name '*.sh' -exec bash -n {} +
if command -v shellcheck >/dev/null 2>&1; then
  find scripts -type f -name '*.sh' -exec shellcheck --severity=style {} +
else
  printf '%s\n' 'NOT RUN: ShellCheck is not installed'
fi
find scripts -type f -name '*.py' -exec python3 -m py_compile {} +
bash scripts/test-gateway.sh
python3 scripts/lint_assets.py assets
EOF
```

The checks mean:

- `bash -n`: parse every shell script; it does not execute the scripts.
- ShellCheck: run the repository's CI severity setting (`--severity=style`). If it is unavailable locally, record it as `NOT RUN`; CI still needs to pass.
- `py_compile`: compile Python files under `scripts/`; it does not test runtime behavior.
- `scripts/test-gateway.sh`: exercise gateway status mapping, URL validation, credential-output protection, and catalogue parsing against local synthetic fixtures. It does not contact a real provider.
- `scripts/lint_assets.py assets`: apply the repository SVG policy. CI also runs XML validation with `xmllint`.

Do not report a check as passing unless you ran it and observed its result. For live gateway checks, read [verification.md](verification.md) and obtain explicit consent; they are not part of this local check block.

## Adding documentation

- Put project-wide procedures and policy in `docs/`; keep detailed skill workflows in the skill references.
- Use relative links for repository files and verify that each target exists on the branch.
- Label every command block with the applicable environment: `[TERMUX]`, `[KALI LINUX]`, `[CLAUDE CODE]`, or `[WEB DASHBOARD]`.
- State prerequisites, side effects, expected output, and how to stop or recover where relevant.
- Distinguish upstream source facts from owner observations and current device evidence.
- Never include real credentials, personal data, unredacted IPs, usernames, or private paths.
- Avoid claiming broad platform support from a single device observation.

## Adding or changing scripts

- Keep scripts read-only unless a narrowly scoped change explicitly requires otherwise and its side effects are documented.
- Reuse helpers in `scripts/lib/`; keep credential values out of output, arguments, and logs.
- Validate gateway destinations before sending credentials. Live requests require clear consent and bounded timeouts.
- Use synthetic fixtures and the local mock server for regression tests; never use real provider credentials in tests.
- Add or update regression coverage in `scripts/test-gateway.sh` when behavior changes.
- Preserve clear PASS/WARN/FAIL distinctions and non-zero exit behavior for documented failures.
- Run the local checks above and rely on CI for the full required quality gate.

## Adding or changing SVG assets

The current `scripts/lint_assets.py` policy is authoritative. Every SVG must:

- Be valid UTF-8 and no larger than 100 KB (102,400 bytes).
- Contain a `<title>` element.
- Contain no `<script>`, `<foreignObject>`, or `<image>` elements.
- Contain no inline `on*` event handlers or CSS `@import`.
- Use no external HTTP(S) resources, external `href` references, or external CSS `url()` references. Local fragment references such as `#gradient` are permitted.
- Use only the SVG and XLink XML namespace URLs already allowed by the linter.

Animated SVGs must include a `prefers-reduced-motion` rule that disables animation and leaves the content readable. Provide a matching `-static.svg` variant for reduced-motion use; static files are exempt from the linter's animation-rule requirement. Keep titles, descriptions, contrast, and phone-width readability meaningful. CI's lint is not a substitute for checking actual rendering.

## Submitting evidence from a new device

Follow [the owner device-validation protocol](device-validation.md) and use its evidence log. Record the device/Android version, Termux source/version, architecture, whether Kali proot is used, relevant tool versions, repository commit, exact check, observed output/status, and exit code.

Only submit observations you actually made. Mark checks not performed `UNTESTED`; do not infer gateway binding, skill behavior, or rendering results from CI. Before sharing evidence, redact:

- Public or private IP addresses and network identifiers.
- Usernames, home-directory names, and personal filesystem paths.
- API tokens, provider credentials, cookies, session identifiers, and authorization headers.
- Any private source, customer data, or other sensitive content.

Keep the unredacted original privately if needed for your own audit trail. Never attach credential files or raw environment dumps.

## Review expectations

Reviewers should be able to understand the problem, scope, evidence, and risk from the PR description and diff. Expect scrutiny of security boundaries, consent, credential handling, Termux/Kali distinctions, shell portability, link validity, and claims of verification. Keep unrelated cleanup out of a focused PR.

## Removing UNVERIFIED / UNTESTED labels

A label is removed only when the exact claim it qualifies is supported by relevant, reproducible evidence:

- `UNTESTED` requires the corresponding test to be run in the named environment, with actual output/status and context recorded.
- `UNVERIFIED` requires evidence that establishes the specific behavior or claim, such as reviewed source for a source-level contract or a real device observation for runtime behavior.
- CI success is evidence only for the checks CI actually runs. It is not phone evidence, provider evidence, or proof of runtime bind behavior.
- A claim about another device or platform needs evidence from that device or platform.

Update the documentation and evidence together. Do not remove a label because a test is planned, because a similar test passed elsewhere, or because a command appears correct by inspection.

## Security reports

Do not create a public issue for a vulnerability. Follow [SECURITY.md](../SECURITY.md) and use GitHub private vulnerability reporting if enabled. If it is unavailable, request a private reporting channel through the repository owner's GitHub profile before sending technical details.
