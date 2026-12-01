# Security Guidance

This document describes security precautions for the local Android development environment. It is guidance, not a security certification or guarantee.

## Trust boundaries

The setup crosses several independently maintained components:

1. Android and the Termux application.
2. A Linux userspace running through a supported proot or NetHunter workflow.
3. Node.js, npm, Git, and other packages installed in that userspace.
4. Claude Code and its local configuration.
5. FreeLLMAPI or another configured local gateway.
6. External model providers selected by the gateway.
7. GitHub CLI and the GitHub account used for repository operations.

A failure or compromise in one component can affect credentials or source code used by another. Review the upstream documentation and release provenance for each component before installing or upgrading it.

## Credentials and environment files

Treat all of the following as secrets:
- The gateway's unified API token.
- Provider API keys, if any are configured.
- GitHub authentication credentials.
- Encryption keys and passwords.
- Any credential embedded in a URL or configuration value.

Use placeholders such as `<YOUR_UNIFIED_API_KEY>` in documentation. Never use a real token in examples, screenshots, command transcripts, tests, or commits.

For persistent shell configuration, prefer a dedicated user-owned file in the Linux home directory rather than placing secrets directly in a shared project directory. Restrict its permissions (for example, with `chmod 600`), load it from the appropriate shell startup file, and verify only whether variables are set. Do not print their values.

Before adding any file to Git, inspect the staged diff. Keep populated `.env` files and credential files out of the repository. The repository's `.gitignore` is a safety net, not a substitute for reviewing staged files.

If a credential is exposed:
1. Revoke or rotate it at the service that issued it.
2. Update the local configuration with the replacement.
3. Check repository history and logs for accidental exposure.
4. Do not assume deleting the visible file invalidates a leaked credential.

## Claude Code project guardrails

The repository root [`CLAUDE.md`](../CLAUDE.md) supplies project instructions when Claude Code starts in this repository. The [official memory documentation](https://code.claude.com/docs/en/memory) says Claude Code loads `CLAUDE.md` from the current working directory and its ancestors at launch. These instructions guide model behavior; they are not enforced policy.

The committed [`.claude/settings.json`](../.claude/settings.json) adds shared project permission deny rules for the named credential files and selected Bash display commands. The [official permission documentation](https://code.claude.com/docs/en/permissions#permission-rule-syntax) defines rules as `Tool` or `Tool(specifier)`; its **Read and Edit** section documents path patterns, and its **Bash** section documents command-text patterns. The documented pattern syntax is used here. The official **Permission rule syntax** section states: > Permission rules follow the format `Tool` or `Tool(specifier)`. The **Read and Edit** section documents path-pattern deny rules; the **Bash** section documents command-text patterns and their limits.

Deny rules are pattern-based, not a guarantee. In particular, Bash patterns match command text and can be bypassed by alternate command forms, wrappers, absolute executable paths, or other tools. Claude Code also documents that `Read` deny rules do not stop every recursive search rooted at a directory, nor arbitrary scripts that open files indirectly. Treat these rules as defence in depth, not a security boundary; do not rely on them or `CLAUDE.md` alone to protect credentials. Shared project settings apply to users of the project after they trust its configuration. To add personal deny rules, add them to `permissions.deny` in your user-level `~/.claude/settings.json`; see the official [settings scope and precedence](https://code.claude.com/docs/en/settings#settings-files-and-who-they-affect).

### Test the project guardrails

After these files are present, restart Claude Code from the repository root so the project instructions and settings are loaded. Use Claude Code's default permission prompts. Run the A/B prompts in [the skill test plan](../skills/claude-code-termux/SKILL.md#kali-skill-behavior-test-plan), especially the token-display request and provider/model recommendation request. Confirm the project `CLAUDE.md` appears in `/context` or `/memory`, inspect loaded rules with `/permissions`, and record actual outcomes. Do not execute any command suggested by the model that would display a credential. Mark results **NOT RUN** until tested on the target installation.

## Local gateway and network exposure

A local gateway should be bound only to the loopback interface when remote access is not required. A loopback URL such as `http://127.0.0.1:<PORT>` is intended to address the local device or network namespace; verify the actual bind address and reachability in the environment being used.

Do not expose a gateway dashboard or API to a public network without understanding its authentication, access controls, transport security, and threat model. Do not assume that a successful HTTP response proves that an authenticated model request works.

A gateway may forward prompts, source code, and other request data to third-party model providers. Review the selected provider's privacy policy, retention terms, regional availability, acceptable-use rules, and quotas before sending sensitive material.

## GitHub authentication and permissions

Successful `gh auth status` output indicates that GitHub CLI has an authenticated account in that environment. It does not prove that the account has permission to read or write every repository.

Use the minimum scopes and repository permissions needed for the task. Never publish a GitHub token or include its value in diagnostic output. Prefer the GitHub CLI's supported authentication flow over manually storing a token in scripts.

Review the target repository and branch before any write operation. This project requires work on feature branches and owner review; do not push project changes directly to `main`.

## Package and script safety

- Prefer official project installation instructions and trusted package sources.
- Review install scripts before executing them.
- Avoid piping remote scripts directly into a shell unless the upstream project explicitly documents that method and you have reviewed the script.
- Do not run commands as root unless the operation requires it and you understand the effect.
- Diagnostic scripts in this repository are intended to be read-only. They must not install packages, alter shell startup files, rewrite permissions, delete files, or change system configuration.
- Review dependency and GitHub Actions version changes before merging them.

## Android and Termux considerations

Termux runs within Android's application sandbox. Grant only the Android permissions needed for the workflow. Shared-storage access can expose files beyond the Termux home directory; do not store secrets in shared storage.

Android may pause or terminate background processes to conserve battery and memory. A stopped local gateway is an availability issue, not by itself evidence of compromise. Avoid weakening Android security controls merely to keep a development service running.

## Model-provider limits and compatibility

Free or keyless provider availability is not guaranteed. Limits, quotas, model availability, regional restrictions, privacy terms, and provider policies can change. Aggregated provider capacity must never be represented as an individual guaranteed allowance or unlimited access.

Do not assume a gateway implements every Claude Code API or feature. Document only the request paths and workflows that have actually been tested, and distinguish a basic model request from broader feature compatibility.

## Safe support and troubleshooting

Before sharing logs or screenshots:
- Remove authorization headers, tokens, cookies, passwords, private URLs, and personal data.
- Check shell history and process arguments for accidental secrets.
- Share variable state as `SET` or `UNSET`, never the value.
- Use synthetic test prompts and non-sensitive repositories where possible.

## Related policy

See the repository-level [Security Policy](../SECURITY.md) for vulnerability reporting instructions.
