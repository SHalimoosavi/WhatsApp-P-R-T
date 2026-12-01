# Frequently asked questions

### What is this project?
A set of Termux/Kali setup references, a Claude Code skill, and diagnostic scripts for a local gateway workflow.

### Do I need Kali?
No. Kali NetHunter Rootless under proot is optional. Termux is the Android shell environment.

### Are Termux and Kali the same environment?
No. They have separate homes, package installations, environment variables, and GitHub CLI authentication state. Kali proot shares the Android host kernel.

### Does GitHub CLI authentication mean I can push to any repository?
No. Authentication identifies the account. Repository access depends on account role, token permissions, organization policy, and repository rules.

### Does gh auth setup-git push my code?
No. It configures Git to use GitHub CLI as an HTTPS credential helper. A push occurs only when the user explicitly runs a Git push command. Never automate or force-push in this workflow.

### How do I log out and revoke GitHub CLI access?
Run `gh auth logout --hostname github.com` separately in Termux and Kali. To revoke the GitHub CLI OAuth authorization across both devices, open [GitHub Settings → Applications](https://github.com/settings/applications), select **GitHub CLI** under Authorized OAuth Apps, and choose **Revoke access**. GitHub documents that this revokes all tokens associated with that app authorization. Independently created PATs and other apps' tokens must be revoked separately. See [GitHub token revocation](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/token-expiration-and-revocation).

### Where is the GitHub CLI token stored?
On the owner's Termux and Kali devices, no keyring is in use; `gh auth status` identifies each environment's separate plaintext `~/.config/gh/hosts.yml`. Owner-observed permissions are 0700 on the directory and 0600 on the file. Check metadata with `ls -ld` and `ls -l`; never print the file. Keep `~/.config/gh` out of Git and backups that leave the device.

### Can I paste gh auth status output into a support request?
Never run `gh auth token` or `gh auth status --show-token`, and never paste their output, a token, or a one-time device code. Even ordinary `gh auth status` output should be checked before sharing.

### Does an available catalogue entry guarantee a successful request?
No. Owner observed runtime statuses including 401, 404, 429, 502, and timeouts. Catalogue availability is not a runtime guarantee.

### Does PASS mean the entry is suitable for coding?
No. PASS means the tested request returned the expected structural response. It does not assess coding quality or suitability. Some catalogue entries may be safety/guard classifiers.

### Why can /v1/models look different?
On one owner-observed FreeLLMAPI build, response shape depended on whether anthropic-version was present. Other builds may differ. See [verification.md](verification.md).

### Is the gateway guaranteed to be loopback-only?
No. The effective listener/bind address on the owner's device remains **UNVERIFIED** until the owner completes the device test. A client URL does not prove the server listener address. See [FreeLLMAPI gateway setup](../skills/claude-code-termux/references/freellmapi-setup.md) for upstream bind defaults and loopback-only guidance.

### Does every Claude Code feature work through the gateway?
**UNTESTED.** Owner's basic connection worked, but broader feature compatibility has not been established.

### Is free, unlimited, or guaranteed capacity promised?
No. Availability, quotas, rate limits, and provider policies can change. This project makes no promise of free, unlimited, or guaranteed capacity.

### Is this project affiliated with Anthropic?
No. This independent project is not affiliated with, endorsed by, or sponsored by Anthropic.
