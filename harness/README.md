# Phase 0 Benchmark and Diagnostics Harness

Zero-dependency toolkit (Python 3 standard library + POSIX bash) for:
- Collecting Apple Silicon GPU, memory, swap, thermal, log, and JFR telemetry (`mac_diag.py`).
- Running diagnostics remotely over SSH from Windows, Linux, or macOS without PowerShell quoting bugs (`run_remote_bench.py`).
- Creating isolated APFS Copy-on-Write Minecraft lab clones (`clone_isolated_instance.sh`).
- Checking privacy, accidental secret/email leaks, and formatting hygiene before commits (`check_repo_hygiene.py`).

## Prerequisites

- Controller workstation: Python 3.9+, OpenSSH client (`ssh`), `git`.
- Mac mini M4 testbed: macOS Apple Silicon, Python 3, Azul Zulu 21 JDK (`jcmd` and `jfr` for `--mode bench`).

## Usage

### 1. Host health preflight (no JFR)

```bash
python3 harness/scripts/run_remote_bench.py --mode host-health --label phase0_preflight
```

### 2. Full benchmark capture while Minecraft runs

```bash
python3 harness/scripts/run_remote_bench.py --mode bench --label exp0a_apple_gl41 --jfr-seconds 10
```

Timestamped JSON and Markdown outputs are written to `harness/results/` (gitignored).

### 3. Direct local run on macOS

```bash
python3 harness/scripts/mac_diag.py --label local_check --skip-jfr --json-out /tmp/mac_diag.json
```

### 4. Clone an isolated lab instance

```bash
bash harness/scripts/clone_isolated_instance.sh \
  --instances-dir "$MAC_INSTANCES_DIR" \
  --source create \
  --target create-oss-lab
```

Pass `--dry-run` to preview the action without writing to disk.

### 5. Run repository hygiene checks

```bash
python3 harness/scripts/check_repo_hygiene.py
```
