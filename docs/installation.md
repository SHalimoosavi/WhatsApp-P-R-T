# Installation overview

This project targets a shell environment on Android through Termux, with an optional Kali NetHunter Rootless environment. These are separate environments with separate home directories, package databases, and tool versions.

> **Scope:** This guide prepares the shell environments only. Claude Code, FreeLLMAPI, provider settings, GitHub CLI authentication, and troubleshooting are covered by separate references in later Phase 3 pull requests.

## Before you begin

- Android device with a supported Termux installation. The owner-verified reference device is Android 16 (API 36), aarch64, using Termux 0.118.3 from F-Droid. These are observations, not minimum requirements.
- Network access and enough free storage for packages and optional Kali rootfs.
- A terminal session in the environment you intend to use. Commands are not interchangeable between Termux and Kali.

## 1. Install Termux

Use the [Termux F-Droid listing](https://f-droid.org/packages/com.termux/) or follow the official [Termux installation guidance](https://github.com/termux/termux-app#installation). Keep Termux and its add-ons from the same distribution source: F-Droid and GitHub builds use different signing keys and must not be mixed.

**Do not use the Google Play build as the supported/current stable installation for this guide.** The official Termux Package Management page states: “Playstore builds are deprecated and no longer supported.” The Termux app's official README separately labels its Google Play distribution an “Experimental branch” and says it has missing functionality and bugs compared with the stable F-Droid build. Use F-Droid or the official GitHub release source described by the [installation guidance](https://github.com/termux/termux-app#installation). See [Package Management](https://github.com/termux/termux-packages/wiki/Package-Management) and the [Google Play status section](https://github.com/termux/termux-app#google-play-store-experimental-branch).

After opening Termux, continue with [Termux installation and base tools](../skills/claude-code-termux/references/termux-installation.md).

**If installation or package updates fail:** check the source/signature of any existing Termux app before changing sources. Do not uninstall an existing Termux installation as a casual repair; its app-private data can be lost. See the official [Termux app installation notes](https://github.com/termux/termux-app#installation).

## 2. Optional: use Kali NetHunter Rootless

Kali is optional. The owner uses Kali NetHunter Rootless through proot. On the owner's device, both `nh` and `nethunter` are executable files in `$PREFIX/bin`; neither is an alias or shell function. Do not assume both commands exist on another device.

Read [Linux and Kali environment notes](../skills/claude-code-termux/references/linux-environment.md) before using Kali. For installation, use the current official [Kali NetHunter Rootless guide](https://www.kali.org/docs/nethunter/nethunter-rootless/). Its installation process can download and execute an installer; review the current official instructions and the installer source before choosing to proceed. This project does not provide a copied or unreviewed remote installer command.

**Discover the available launcher:**

```bash
# [TERMUX]
type -a nh nethunter
```

Use whichever executable is present. The Kali guide's exact note is: “The command `nethunter` can be abbreviated to `nh`.” This describes the documented command abbreviation; the owner's device independently has both executable paths under `$PREFIX/bin`.

## 3. Verify the environment

Run the read-only checks in the environment you plan to use. They report paths and versions; versions vary by environment and repository state.

```bash
# [TERMUX]
printf 'HOME=%s\\nPREFIX=%s\\nTMPDIR=%s\\n' "$HOME" "$PREFIX" "$TMPDIR"
uname -m
node --version
npm --version
git --version
```

```bash
# [KALI LINUX]
printf 'HOME=%s\\n' "$HOME"
uname -m
command -v node
command -v npm
command -v git
node --version
npm --version
git --version
```

The owner-reported reference homes are `/data/data/com.termux/files/home` in Termux and `/home/kali` in Kali. On the owner's device, Node.js/npm/Git versions differ between the two environments; do not treat those version strings as requirements.

## 4. Run the project verification path

From a clone of this repository, use the Phase 2 checks rather than relying on version strings alone:

```bash
# [TERMUX] or [KALI LINUX] — run in the repository root
bash scripts/preflight.sh
bash scripts/verify-installation.sh
bash scripts/diagnose.sh
```

See [Verification and test expectations](verification.md) for what these checks do and do not prove. A successful local check is not a guarantee of provider capacity, service availability, or compatibility with every model or workload.

## Notes and limitations

- Termux and Kali are distinct environments. Installing a tool in one does not install it in the other.
- Kali running under proot shares the Android host kernel; `uname` does not identify a separate Kali kernel.
- Termux does not provide the conventional Linux `/etc/os-release` file. Do not use its absence as an installation failure.
- On the owner's Termux device, writing to `/tmp` failed with permission denied. Use `$TMPDIR` or `$PREFIX/tmp` for temporary files.
- Network, package mirror, regional, provider, and terms-of-service restrictions may affect availability. No free, unlimited, or guaranteed capacity is promised.

## Claude Code platform position

**Official requirements checked: 30 November 2026.** Anthropic's [Claude Code setup page](https://code.claude.com/docs/en/setup), under “System requirements”, lists these operating systems: macOS 13.0 or later; Windows 10 version 1809 or later or Windows Server 2019 or later; Ubuntu 20.04 or later; Debian 10 or later; and Alpine Linux 3.19 or later. It lists 4 GB or more RAM and an x64 or ARM64 processor, an internet connection, and Bash, Zsh, PowerShell, or CMD as supported shells. It also points users to Anthropic's supported-countries list. Its additional-dependencies subsection says ripgrep is usually included and Git is optional. **Android and Termux are not listed.** Kali Linux and Kali NetHunter proot are not named in that platform list either. See the [official requirements](https://code.claude.com/docs/en/setup#system-requirements).

The project's validated Claude Code path is the owner's Kali NetHunter environment under proot: Claude Code 2.1.332, with one successful request through the configured FreeLLMAPI gateway. This is owner-observed validation on that setup, not an Anthropic support claim or broad compatibility guarantee.

Native Claude Code in Termux is **UNVERIFIED** and is **not recommended by this project**. The owner has not installed or tested it there. Third-party community installers and patched-binary approaches exist, but reports conflict: some users report successful runs while others report installation or runtime failures. These methods are not endorsed by this project. Many publish instructions that download a remote script and pipe it directly to a shell; this project will not recommend that practice unless the reader first downloads and reviews the script.

Termux's role in this project is the repository checkout, project scripts, optional FreeLLMAPI gateway, and launcher into the Kali proot environment. If the owner experiments with Claude Code directly in Termux, that work must be recorded separately with the actual device/environment, version, commands, and output. Such an experiment must not be represented as a project-supported installation or validated project path. See the upstream [Anthropic Android/Termux compatibility issue](https://github.com/anthropics/claude-code/issues/50270) for the evolving community discussion; it is not an installation recommendation.
