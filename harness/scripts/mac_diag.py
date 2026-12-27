#!/usr/bin/env python3
"""mac_diag.py - Non-invasive Apple Silicon diagnostics and JFR harness.

Designed to run natively on macOS or piped into `ssh <host> python3 -`.
Uses Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import platform
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def run_cmd(cmd: list[str], timeout: int = 20) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", f"command timed out after {timeout}s"


def parse_ioreg_gpu_sample() -> dict[str, Any]:
    rc, out, err = run_cmd(["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"], timeout=10)
    if rc != 0 or not out:
        return {"error": err or f"ioreg exit {rc}"}

    patterns = {
        "device_utilization_pct": r'"Device Utilization %"\s*=\s*(\d+)',
        "renderer_utilization_pct": r'"Renderer Utilization %"\s*=\s*(\d+)',
        "tiler_utilization_pct": r'"Tiler Utilization %"\s*=\s*(\d+)',
        "in_use_system_memory_bytes": r'"In use system memory"\s*=\s*(\d+)',
        "alloc_system_memory_bytes": r'"Alloc system memory"\s*=\s*(\d+)',
    }
    sample: dict[str, Any] = {}
    for key, pat in patterns.items():
        m = re.search(pat, out)
        if m:
            val = int(m.group(1))
            sample[key] = val
            if key.endswith("_bytes"):
                mb_key = key.replace("_bytes", "_mb")
                sample[mb_key] = round(val / (1024 * 1024), 1)
    return sample


def sample_gpu(samples: int = 3, interval_sec: float = 1.0) -> dict[str, Any]:
    raw_samples: list[dict[str, Any]] = []
    for i in range(max(1, samples)):
        raw_samples.append(parse_ioreg_gpu_sample())
        if i + 1 < samples:
            time.sleep(interval_sec)

    summary: dict[str, Any] = {}
    numeric_keys = [
        "device_utilization_pct",
        "renderer_utilization_pct",
        "tiler_utilization_pct",
        "in_use_system_memory_mb",
        "alloc_system_memory_mb",
    ]
    for key in numeric_keys:
        vals = [s[key] for s in raw_samples if isinstance(s.get(key), (int, float))]
        if vals:
            summary[key] = {
                "min": min(vals),
                "avg": round(sum(vals) / len(vals), 2),
                "max": max(vals),
            }
    return {"samples": raw_samples, "summary": summary}


def collect_system_info() -> dict[str, Any]:
    _, sw_vers, _ = run_cmd(["sw_vers"], timeout=5)
    _, uname_m, _ = run_cmd(["uname", "-m"], timeout=5)
    _, uptime_out, _ = run_cmd(["uptime"], timeout=5)
    _, mem_pressure, _ = run_cmd(["memory_pressure", "-Q"], timeout=10)
    _, swap_usage, _ = run_cmd(["sysctl", "vm.swapusage"], timeout=5)
    _, therm_out, _ = run_cmd(["pmset", "-g", "therm"], timeout=5)

    sw_map: dict[str, str] = {}
    for line in sw_vers.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            sw_map[k.strip()] = v.strip()

    free_pct = None
    m_free = re.search(r"System-wide memory free percentage:\s*(\d+)%", mem_pressure)
    if m_free:
        free_pct = int(m_free.group(1))

    therm_warnings = 0
    if "No thermal warning level has been recorded" in therm_out:
        therm_warnings = 0
    elif re.search(r"thermal warning", therm_out, re.IGNORECASE):
        therm_warnings = 1

    return {
        "os": platform.system(),
        "arch": uname_m or platform.machine(),
        "macos_product": sw_map.get("ProductName", ""),
        "macos_version": sw_map.get("ProductVersion", ""),
        "macos_build": sw_map.get("BuildVersion", ""),
        "uptime": uptime_out,
        "memory_free_pct": free_pct,
        "memory_pressure_raw": mem_pressure,
        "swap_usage_raw": swap_usage,
        "thermal_raw": therm_out,
        "thermal_warning_detected": bool(therm_warnings),
    }


def detect_minecraft_pid() -> int | None:
    rc, out, _ = run_cmd(["pgrep", "-fl", "java"], timeout=5)
    if rc != 0 or not out:
        return None
    markers = ("neoforge", "bootstraplauncher", "net.minecraft", "minecraft", "lwjgl")
    for line in out.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) < 2:
            continue
        pid_s, cmdline = parts
        low = cmdline.lower()
        if any(m in low for m in markers):
            try:
                return int(pid_s)
            except ValueError:
                continue
    return None


def resolve_java_home(explicit: str | None) -> str | None:
    candidates = [
        explicit,
        os.environ.get("JAVA_HOME"),
        str(Path.home() / "Library/Java/JavaVirtualMachines/zulu-21.jdk/Contents/Home"),
        "/Library/Java/JavaVirtualMachines/openjdk-21.jdk/Contents/Home",
    ]
    for cand in candidates:
        if cand and (Path(cand) / "bin" / "jcmd").exists():
            return cand
    return None


def parse_jfr_top_methods(jfr_bin: str, jfr_path: str, event_name: str, limit: int = 12) -> dict[str, Any]:
    rc, out, err = run_cmd([jfr_bin, "print", "--events", event_name, jfr_path], timeout=45)
    if rc != 0:
        return {"error": err or f"jfr print exit {rc}", "total_samples": 0, "top": []}

    blocks = out.split(event_name)
    counts: collections.Counter[str] = collections.Counter()
    total = 0
    for blk in blocks[1:]:
        stack_m = re.search(r"stackTrace\s*=\s*\[(.*?)\]", blk, re.DOTALL)
        if not stack_m:
            continue
        lines = [ln.strip() for ln in stack_m.group(1).splitlines() if ln.strip()]
        if not lines:
            continue
        total += 1
        top_frame = lines[0].rstrip(",")
        top_frame = re.sub(r"\s+line:\s*\d+", "", top_frame)
        counts[top_frame] += 1

    top = [
        {
            "method": name,
            "samples": count,
            "pct": round((count / total) * 100.0, 1) if total else 0.0,
        }
        for name, count in counts.most_common(limit)
    ]
    return {"total_samples": total, "top": top}


def run_jfr_profile(pid: int, duration_sec: int, java_home: str) -> dict[str, Any]:
    jcmd = str(Path(java_home) / "bin" / "jcmd")
    jfr = str(Path(java_home) / "bin" / "jfr")
    jfr_path = f"/tmp/mc_gl46_bench_{pid}_{int(time.time())}.jfr"

    rc, out, err = run_cmd(
        [
            jcmd,
            str(pid),
            "JFR.start",
            "name=gl46bench",
            "settings=profile",
            f"duration={duration_sec}s",
            f"filename={jfr_path}",
        ],
        timeout=15,
    )
    if rc != 0:
        return {"error": f"JFR.start failed: {err or out}", "pid": pid}

    gpu_during = sample_gpu(samples=min(max(3, duration_sec // 3), 5), interval_sec=2.0)
    remaining = max(2, duration_sec + 2 - int(len(gpu_during["samples"]) * 2.0))
    time.sleep(remaining)

    native_summary = parse_jfr_top_methods(jfr, jfr_path, "jdk.NativeMethodSample", limit=15)
    java_summary = parse_jfr_top_methods(jfr, jfr_path, "jdk.ExecutionSample", limit=15)

    try:
        Path(jfr_path).unlink(missing_ok=True)
    except OSError:
        pass

    return {
        "pid": pid,
        "duration_sec": duration_sec,
        "java_home_found": True,
        "gpu_during_jfr": gpu_during,
        "native_method_samples": native_summary,
        "execution_samples": java_summary,
    }


def scan_latest_log(log_path: Path) -> dict[str, Any]:
    if not log_path.exists():
        return {"found": False, "path": str(log_path)}

    text = log_path.read_text(encoding="utf-8", errors="replace")
    findings: dict[str, Any] = {
        "found": True,
        "gl_version_lines": [],
        "gl_renderer_lines": [],
        "backend_lines": [],
        "oit_lines": [],
        "dsa_lines": [],
        "shader_error_count": 0,
        "shader_error_samples": [],
    }
    error_lines: list[str] = []
    for line in text.splitlines():
        if re.search(r"OpenGL\s+(version|debug)|GL_VERSION", line, re.IGNORECASE):
            findings["gl_version_lines"].append(line.strip()[:220])
        if re.search(r"GL_RENDERER|zink|KosmicKrisp|Apple M\d", line, re.IGNORECASE):
            if "renderer" in line.lower() or "zink" in line.lower() or "kosmickrisp" in line.lower():
                findings["gl_renderer_lines"].append(line.strip()[:220])
        if re.search(r"colorwheel:(instancing|indirect)|flywheel:.*backend", line, re.IGNORECASE):
            findings["backend_lines"].append(line.strip()[:220])
        if "Is OIT supported" in line:
            findings["oit_lines"].append(line.strip()[:220])
        if "DSAUnsupported" in line or "DSA" in line:
            if "iris" in line.lower() or "dsa" in line.lower():
                findings["dsa_lines"].append(line.strip()[:220])
        if re.search(r"shader.*(error|fail)|GLSL.*error|could not compile", line, re.IGNORECASE):
            error_lines.append(line.strip()[:220])

    for k in ("gl_version_lines", "gl_renderer_lines", "backend_lines", "oit_lines", "dsa_lines"):
        findings[k] = findings[k][-5:]
    findings["shader_error_count"] = len(error_lines)
    findings["shader_error_samples"] = error_lines[:10]
    return findings


def render_markdown(report: dict[str, Any]) -> str:
    sys_info = report["system"]
    gpu_sum = report["gpu"]["summary"]
    lines = [
        f"# Benchmark Report: {report['label']}",
        "",
        f"- Timestamp (UTC): `{report['timestamp_utc']}`",
        f"- OS: `{sys_info.get('macos_product')} {sys_info.get('macos_version')} ({sys_info.get('macos_build')})` `{sys_info.get('arch')}`",
        f"- Uptime: `{sys_info.get('uptime')}`",
        f"- Memory free: `{sys_info.get('memory_free_pct')}%`",
        f"- Swap: `{sys_info.get('swap_usage_raw')}`",
        f"- Thermal warning: `{sys_info.get('thermal_warning_detected')}`",
        "",
        "## GPU Telemetry (IOAccelerator)",
        "",
        "| Metric | Min | Avg | Max | GL 4.1 Baseline |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    baseline_map = {
        "device_utilization_pct": "75% - 79%",
        "renderer_utilization_pct": "72% - 76%",
        "tiler_utilization_pct": "72% - 76%",
        "in_use_system_memory_mb": "1,474 - 1,604 MB",
        "alloc_system_memory_mb": "2,682 - 2,708 MB",
    }
    for key, base in baseline_map.items():
        if key in gpu_sum:
            s = gpu_sum[key]
            lines.append(f"| `{key}` | `{s['min']}` | `{s['avg']}` | `{s['max']}` | `{base}` |")
        else:
            lines.append(f"| `{key}` | `n/a` | `n/a` | `n/a` | `{base}` |")

    jfr = report.get("jfr")
    if jfr and "error" not in jfr:
        native = jfr.get("native_method_samples", {})
        lines.extend([
            "",
            f"## JFR NativeMethodSample (PID `{jfr['pid']}`, total `{native.get('total_samples', 0)}`)",
            "",
            "| Method | Samples | Share |",
            "| :--- | :--- | :--- |",
        ])
        for row in native.get("top", [])[:10]:
            lines.append(f"| `{row['method']}` | `{row['samples']}` | `{row['pct']}%` |")
    elif jfr and "error" in jfr:
        lines.extend(["", f"## JFR Status", "", f"- Error: `{jfr['error']}`"])

    log = report.get("log_scan")
    if log and log.get("found"):
        lines.extend([
            "",
            "## Log Scan Highlights",
            "",
            f"- Shader error count: `{log['shader_error_count']}`",
            f"- Backend lines: `{log['backend_lines']}`",
            f"- OIT lines: `{log['oit_lines']}`",
            f"- DSA lines: `{log['dsa_lines']}`",
        ])

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Apple Silicon macOS diagnostics and JFR harness.")
    parser.add_argument("--label", default="unnamed_run", help="Experiment label.")
    parser.add_argument("--pid", type=int, default=None, help="Target Minecraft Java PID.")
    parser.add_argument("--java-home", default=None, help="JAVA_HOME containing bin/jcmd and bin/jfr.")
    parser.add_argument("--log-file", default=None, help="Path to Minecraft latest.log.")
    parser.add_argument("--instance-dir", default=None, help="Minecraft instance dir (used to locate logs/latest.log).")
    parser.add_argument("--jfr-seconds", type=int, default=10, help="JFR recording duration in seconds.")
    parser.add_argument("--gpu-samples", type=int, default=3, help="Number of IOAccelerator samples.")
    parser.add_argument("--skip-jfr", action="store_true", help="Skip JFR profiling.")
    parser.add_argument("--json-out", default=None, help="Write JSON report to this path.")
    parser.add_argument("--md-out", default=None, help="Write Markdown report to this path.")
    args = parser.parse_args()

    sys_info = collect_system_info()
    gpu_data = sample_gpu(samples=args.gpu_samples, interval_sec=1.0)

    jfr_data: dict[str, Any] | None = None
    if not args.skip_jfr:
        pid = args.pid or detect_minecraft_pid()
        if pid is None:
            jfr_data = {"error": "No running Minecraft Java PID detected."}
        else:
            java_home = resolve_java_home(args.java_home)
            if not java_home:
                jfr_data = {"error": "JAVA_HOME with bin/jcmd not found.", "pid": pid}
            else:
                jfr_data = run_jfr_profile(pid=pid, duration_sec=args.jfr_seconds, java_home=java_home)
                if "gpu_during_jfr" in jfr_data and jfr_data["gpu_during_jfr"].get("summary"):
                    gpu_data = jfr_data["gpu_during_jfr"]

    log_data: dict[str, Any] | None = None
    if args.log_file:
        log_data = scan_latest_log(Path(args.log_file))
    elif args.instance_dir:
        candidate = Path(args.instance_dir) / "logs" / "latest.log"
        log_data = scan_latest_log(candidate)

    report = {
        "label": args.label,
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "system": sys_info,
        "gpu": gpu_data,
        "jfr": jfr_data,
        "log_scan": log_data,
    }

    payload = json.dumps(report, indent=2)
    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(payload + "\n", encoding="utf-8")

    if args.md_out:
        md_p = Path(args.md_out)
        md_p.parent.mkdir(parents=True, exist_ok=True)
        md_p.write_text(render_markdown(report), encoding="utf-8")

    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
