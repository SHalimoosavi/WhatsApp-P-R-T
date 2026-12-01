# Architecture and trust boundaries

## System overview

Conceptual path for the owner's observed setup. This does not assert a network bind address or guarantee every layer is installed on every device.

~~~text
[Android device]
      |
      v
[Termux app / Android sandbox]
      |
      +---- optional proot entry ----+
      |                              |
      v                              v
[Termux shell and tools]       [Kali Linux userspace]
                                     |
                                     v
                              [Claude Code CLI]
                                     |
                                     v
                              [Local gateway]
                                     |
                                     v
                         [External provider services]
~~~

The owner's common workflow is Android → Termux → Kali proot → Claude Code → local FreeLLMAPI gateway → configured provider service(s). Termux and Kali are separate userspaces with separate homes, package installations, and GitHub CLI credential state. Kali proot shares the Android host kernel; it is not a separately booted kernel.

## Layer responsibilities

| Layer | Responsibility | Known constraints/evidence |
|---|---|---|
| Android | Hosts Termux and its app sandbox. | Android permissions and process lifecycle can affect background services. |
| Termux | Primary Android shell and package environment for Git, Node.js, and gh. | Owner observed no /etc/os-release, denied writes to /tmp, and restricted ss. Use $TMPDIR/$PREFIX/tmp for temporary files. |
| Kali proot | Optional Linux userspace entered from Termux using nh or nethunter if present. | Shares Android host kernel. Owner observed ss restrictions. Home and installed tools are separate from Termux. |
| Claude Code | CLI client that reads project files and sends requests to configured API endpoint. | Owner tested a basic connection on one setup. Broader feature compatibility through gateway is **UNTESTED**. |
| Local gateway | FreeLLMAPI server/dashboard; holds unified client key and configured upstream credentials. | Effective listener/bind address on the owner's device is **UNVERIFIED** pending device test. For upstream bind defaults and loopback-only guidance, see [FreeLLMAPI gateway setup](../skills/claude-code-termux/references/freellmapi-setup.md); upstream defaults do not establish the device's effective listener. |
| Providers | Receive requests routed by gateway and return responses/errors. | Availability, quotas, privacy, retention, and compatibility vary. No provider is asserted or recommended. |

## Repository layout

| Path | Responsibility |
|---|---|
| scripts/preflight.sh | Read-only environment preflight. |
| scripts/verify-installation.sh | Installation/environment verification. |
| scripts/diagnose.sh | Gateway and environment diagnostic summary. |
| scripts/test-gateway.sh | Local mock-based regression tests for status mapping and catalogue parsing. |
| scripts/lib/ | Shared shell functions and parsing/validation helpers. |
| scripts/fixtures/ | Synthetic parser fixtures, not live provider catalogues. |
| docs/installation.md | Termux and optional Kali preparation overview. |
| docs/verification.md | Script contract, status mapping, catalogue behavior, and owner evidence. |
| docs/security.md | Credential, network, and trust-boundary guidance. |
| skills/claude-code-termux/references/ | Detailed Termux, Kali, Claude Code, gateway, GitHub CLI, and troubleshooting references. |

This repository documents and validates the local workflow. The gateway is a separate upstream repository and is not vendored here.

## Credentials and their locations

These credentials have different purposes and must not be interchanged:

1. **GitHub CLI credential:** authenticates gh and, after gh auth setup-git, HTTPS Git operations. Owner observed no keyring in either environment: both Termux and Kali use their separate plaintext `$HOME/.config/gh/hosts.yml` credential files. Owner-checked modes were 0700 for `~/.config/gh` and 0600 for `hosts.yml`. Never print this file or run token-display commands; keep `~/.config/gh` out of Git and backups that leave the device. See [GitHub CLI setup](../skills/claude-code-termux/references/github-cli-setup.md) for safe permission checks and revocation.
2. **Gateway unified API key:** authenticates Claude Code or another compatible client to the local gateway. It belongs in the user's private shell/environment configuration and is sent as a Bearer token. Project scripts avoid printing it.
3. **Provider credentials:** **[WEB DASHBOARD]** credentials are entered in the local FreeLLMAPI dashboard and stored by the gateway in its SQLite database, normally server/data/freeapi.db. They authenticate the gateway to upstream services; they are not the unified client key.
4. **Gateway encryption key:** the pinned FreeLLMAPI revision uses ENCRYPTION_KEY to encrypt stored provider credentials. In the documented development fallback, a key file may be created at server/data/.encryption-key if an explicit key is not supplied. The owner did not establish that this fallback file existed in the observed instance. Back up the database and its matching key together. Do not delete or rotate the key without the upstream re-encryption procedure.

Never commit credentials, include them in screenshots, paste them into chat, or put them in command-line arguments. See [GitHub CLI setup](../skills/claude-code-termux/references/github-cli-setup.md), [persistent configuration](../skills/claude-code-termux/references/persistent-configuration.md), and [FreeLLMAPI setup](../skills/claude-code-termux/references/freellmapi-setup.md).

## Trust boundaries

- **Android ↔ Termux:** Termux has app-private storage. Shared-storage permissions broaden file exposure; keep source and secrets in private home directories.
- **Termux ↔ Kali proot:** separate user environments. Processes, variables, credentials, and packages in one are not automatically present in the other.
- **Claude Code ↔ local gateway:** client sends prompts, source snippets, and credentials to configured gateway. Effective listener/bind address is **UNVERIFIED** until owner completes the device test. See [FreeLLMAPI gateway setup](../skills/claude-code-termux/references/freellmapi-setup.md) for upstream bind and loopback-only guidance; this architecture document does not assert a gateway bind address.
- **Gateway ↔ providers:** prompts and request data may be forwarded to third parties. Review each provider's privacy, retention, policy, regional, and quota terms independently.
- **GitHub CLI ↔ GitHub:** authentication does not imply repository write access. Account role, token scopes/fine-grained access, SSO, and branch rules are separate controls.
- **Scripts ↔ host:** scripts are intended to be read-only. Run only from a trusted checkout and inspect outputs.

## Observed gateway behavior

Owner reports live outcomes including HTTP 200, 401 for a wrong token, 404 for an unknown model, 429, 502, and timeout. On one observed FreeLLMAPI build, /v1/models response shape changed depending on whether anthropic-version was present. An entry marked available did not guarantee a successful Messages request. PASS means that the tested request returned the expected structural response; it does not establish coding suitability.

See [verification.md](verification.md) for detailed status mapping. The catalogue is not a recommendation or ranking.

## Limitations and unverified items

- Effective gateway bind address on owner's device: **UNVERIFIED**.
- Compatibility of Claude Code features beyond owner's basic successful connection: **UNTESTED**.
- Support for every tool, streaming mode, permission flow, selection behavior, or future client release is not established.
- Provider uptime, rate limits, free capacity, and successful responses are not guaranteed.
- Catalogue response shapes are build- and request-dependent; observed header behavior is not a universal API contract.
- Not every catalogue entry is necessarily a chat or coding model.
- Termux/Kali package versions and OS behavior change; owner-reported versions are evidence, not requirements.
- No maintainer device commands or live provider requests were run for this documentation change.

## Owner validation

After reviewing the branch, test the actual listener from the intended environment, confirm whether client and server share the same loopback namespace, and test the Claude Code features you intend to use. Record observations separately from source-level expectations.
