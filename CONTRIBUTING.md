# Contributing to macos-mc-gl46-metal

Contributions focused on empirical benchmarking, OpenGL 4.6 runtime stability, native Metal interop, and reproducible tooling are welcome.

## 1. Privacy and hygiene rules

Never commit private IPv4 addresses (RFC1918 or Tailscale CGNAT), Tailscale MagicDNS hostnames (`*.ts.net`), remote desktop IDs, passwords, tokens, API keys, private SSH keys, local macOS/Windows usernames inside absolute paths, personal email addresses (GitHub noreply addresses are preferred), or raw `.jfr`, `.log`, `.zip`, `.tar.gz`, and `harness/results/` captures.

Store host connection details only in a local `.env` file copied from `.env.example`.

Before opening a pull request, run `make check` or execute the checks directly:

```bash
python3 harness/scripts/check_repo_hygiene.py
python3 -m py_compile harness/scripts/mac_diag.py harness/scripts/run_remote_bench.py harness/scripts/check_repo_hygiene.py
python3 -m unittest discover -s tests -v
bash -n harness/scripts/clone_isolated_instance.sh runtime/wrappers/java-macos-safe-wrapper.sh.example
```

## 2. Experimental discipline

- Run every driver, wrapper, and rendering-mod test inside an isolated APFS Copy-on-Write clone (`create-oss-lab`).
- Change one variable per benchmark report.
- Follow the pre-flight gate and warm-up window in [docs/PHASE0_BENCHMARK_CHECKLIST.md](docs/PHASE0_BENCHMARK_CHECKLIST.md).
- Attach summarized numbers using [harness/templates/experiment_report_template.md](harness/templates/experiment_report_template.md) or the Benchmark Report issue form.
- State hardware (`M1`/`M2`/`M3`/`M4`), macOS version, Java runtime, and exact mod/driver versions and checksums.

## 3. Code and documentation style

- Keep prose plain and direct in English.
- Use standard ASCII punctuation (commas, periods, colons, ASCII hyphens `-`). Avoid em dashes and en dashes.
- Avoid decorative emojis in docs, code comments, issue titles, and commit messages.
- Keep scripts dependency-free (Python standard library and POSIX bash) unless a change justifies a new pinned dependency.

## 4. Commit and pull request workflow

1. Fork the repository or branch from `main`.
2. Use Conventional Commits: `feat(harness):`, `fix(runtime):`, `docs(baseline):`, `perf(native):`, `ci:`, or `chore:`.
3. Verify local checks pass and open a pull request filling out the PR template.
4. Keep each pull request scoped to a single area (`harness/`, `runtime/`, `native/`, `mod/`, or `docs/`).
