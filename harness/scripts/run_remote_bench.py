#!/usr/bin/env python3
"""run_remote_bench.py - Run mac_diag.py over SSH using local .env settings.

Pipes mac_diag.py via stdin to `ssh ... python3 -` to avoid Windows PowerShell 5.1
quoting issues. Writes timestamped JSON and Markdown outputs into harness/results/.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shlex
import subprocess
import sys
from pathlib import Path

from mac_diag import render_markdown


REPO_ROOT = Path(__file__).resolve().parents[2]
DIAG_SCRIPT = Path(__file__).resolve().parent / "mac_diag.py"
RESULTS_DIR = REPO_ROOT / "harness" / "results"


def load_dotenv(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.exists():
        return values
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def build_ssh_base(env: dict[str, str]) -> list[str]:
    host = env.get("MAC_SSH_HOST", "").strip()
    user = env.get("MAC_SSH_USER", "").strip()
    port = env.get("MAC_SSH_PORT", "22").strip() or "22"
    identity = env.get("MAC_SSH_IDENTITY_FILE", "").strip()

    if not host or host.startswith("<"):
        raise ValueError("MAC_SSH_HOST is not configured in .env")

    target = f"{user}@{host}" if user and not user.startswith("<") else host
    cmd = [
        "ssh",
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=8",
        "-p",
        port,
    ]
    if identity:
        cmd.extend(["-i", identity])
    cmd.append(target)
    return cmd


def print_summary(report: dict) -> None:
    sys_info = report.get("system", {})
    gpu_sum = report.get("gpu", {}).get("summary", {})
    print("=== Remote Diagnostics Summary ===")
    print(f"Label          : {report.get('label')}")
    print(f"macOS          : {sys_info.get('macos_product')} {sys_info.get('macos_version')} ({sys_info.get('macos_build')}) {sys_info.get('arch')}")
    print(f"Uptime         : {sys_info.get('uptime')}")
    print(f"Memory Free    : {sys_info.get('memory_free_pct')}%")
    print(f"Swap           : {sys_info.get('swap_usage_raw')}")
    print(f"Thermal Warn   : {sys_info.get('thermal_warning_detected')}")
    for key in ("device_utilization_pct", "renderer_utilization_pct", "tiler_utilization_pct", "in_use_system_memory_mb"):
        if key in gpu_sum:
            s = gpu_sum[key]
            print(f"GPU {key:26s}: min={s['min']} avg={s['avg']} max={s['max']}")
    jfr = report.get("jfr")
    if jfr and "error" in jfr:
        print(f"JFR            : {jfr['error']}")
    elif jfr:
        native = jfr.get("native_method_samples", {})
        print(f"JFR Native Tot : {native.get('total_samples', 0)} (PID {jfr.get('pid')})")
        for row in native.get("top", [])[:5]:
            print(f"  - {row['method']}: {row['samples']} ({row['pct']}%)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute mac_diag.py remotely on Mac mini M4 via SSH.")
    parser.add_argument("--mode", choices=["host-health", "bench"], default="host-health")
    parser.add_argument("--label", default="phase0_run")
    parser.add_argument("--jfr-seconds", type=int, default=10)
    parser.add_argument("--pid", type=int, default=None)
    parser.add_argument("--env-file", default=str(REPO_ROOT / ".env"))
    args = parser.parse_args()

    env = load_dotenv(Path(args.env_file))
    try:
        ssh_cmd = build_ssh_base(env)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    remote_args = ["python3", "-", "--label", args.label, "--jfr-seconds", str(args.jfr_seconds)]
    if args.mode == "host-health":
        remote_args.append("--skip-jfr")
    else:
        java_home = env.get("MAC_JAVA_HOME", "").strip()
        if java_home and not java_home.startswith("<"):
            remote_args.extend(["--java-home", java_home])
        instances_dir = env.get("MAC_INSTANCES_DIR", "").strip()
        lab_instance = env.get("MAC_LAB_INSTANCE", "create-oss-lab").strip()
        if instances_dir and not instances_dir.startswith("<"):
            remote_args.extend(["--instance-dir", f"{instances_dir}/{lab_instance}"])
        if args.pid is not None:
            remote_args.extend(["--pid", str(args.pid)])

    remote_shell = " ".join(shlex.quote(part) for part in remote_args)
    full_cmd = ssh_cmd + [remote_shell]

    script_bytes = DIAG_SCRIPT.read_bytes()
    proc = subprocess.run(full_cmd, input=script_bytes, capture_output=True, timeout=max(60, args.jfr_seconds + 45))
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr.decode("utf-8", errors="replace"))
        sys.stderr.write(proc.stdout.decode("utf-8", errors="replace"))
        return proc.returncode

    raw_out = proc.stdout.decode("utf-8", errors="replace").strip()
    try:
        report = json.loads(raw_out)
    except json.JSONDecodeError as exc:
        print(f"[ERROR] Failed to parse remote JSON: {exc}", file=sys.stderr)
        print(raw_out, file=sys.stderr)
        return 1

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_label = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in args.label)
    json_path = RESULTS_DIR / f"{ts}_{safe_label}.json"
    md_path = RESULTS_DIR / f"{ts}_{safe_label}.md"

    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")

    print_summary(report)
    print(f"Saved JSON     : {json_path}")
    print(f"Saved Markdown : {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
