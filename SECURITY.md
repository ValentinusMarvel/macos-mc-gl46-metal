# Security Policy

## Supported versions

This project is currently in Phase 0 (research, benchmarking harness, and documentation). Only the latest commit on the `main` branch receives security updates.

| Branch / Version | Supported |
| :--- | :--- |
| `main` (Phase 0) | Yes |
| Earlier commits | No |

## Reporting a vulnerability

Do not open a public issue for security vulnerabilities or accidental credential leaks.

Submit reports through [GitHub Private Vulnerability Reporting](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/security/advisories/new) with affected file paths, minimal reproduction steps, and impact details. Published advisories appear on the [Security Advisories page](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/security/advisories).

A maintainer will acknowledge valid reports within 72 hours and coordinate a fix before public disclosure. See [GitHub's private vulnerability reporting documentation](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability) for submission mechanics.

## Scope notes

- `harness/scripts/mac_diag.py` and `harness/scripts/run_remote_bench.py` execute read-only diagnostics or SSH commands defined by the operator's local `.env`. Report any command injection, unsafe path traversal, or unintentional secret-logging flaw.
- `harness/scripts/clone_isolated_instance.sh` handles recursive directory copies; report any edge case that could target or alter a directory outside the requested lab path.
- If a commit or pull request accidentally exposes a private IP, hostname, token, or personal path, report it privately so history remediation can happen quickly.
