#!/usr/bin/env python3
"""check_repo_hygiene.py - Privacy, secret-leak, and formatting hygiene gate.

Scans files visible to git (tracked and non-ignored untracked files) for:
- Private IPv4 ranges (RFC1918 and Tailscale CGNAT)
- Tailscale MagicDNS hostnames
- Hardcoded personal macOS or Windows home directory paths
- Accidental personal Gmail addresses (non-noreply)
- Forbidden em dash and en dash characters
- Accidentally tracked .env files
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]

PRIVATE_IPV4_RE = re.compile(
    r"\b(?:"
    r"192\.168\.\d{1,3}\.\d{1,3}"
    r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
    r"|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3}"
    r"|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}"
    r")\b"
)

TS_NET_RE = re.compile(r"\b[a-zA-Z0-9][a-zA-Z0-9-]*\.ts\.net\b", re.IGNORECASE)

MAC_USER_PATH_RE = re.compile(r"/Users/([a-zA-Z0-9._-]+)/")
WIN_USER_PATH_RE = re.compile(r"[A-Za-z]:\\Users\\([a-zA-Z0-9._-]+)\\")

PERSONAL_GMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@gmail\.com\b", re.IGNORECASE)

ALLOWED_USER_PLACEHOLDERS = {
    "user",
    "username",
    "example",
    "runner",
    "your-user",
    "your_user",
    "shared",
}

FORBIDDEN_DASHES = ("\u2014", "\u2013")

BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico",
    ".pdf", ".zip", ".gz", ".tar", ".jar", ".jfr",
    ".dylib", ".so", ".dll", ".exe", ".bin", ".class",
}


def git_list_files(args: list[str]) -> list[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def is_allowed_user(name: str) -> bool:
    if name.lower() in ALLOWED_USER_PLACEHOLDERS:
        return True
    return name.startswith("<") and name.endswith(">")


def main() -> int:
    findings: list[str] = []

    tracked = git_list_files(["ls-files", "--cached"])
    for rel in tracked:
        norm = rel.replace("\\", "/")
        if norm == ".env" or (norm.startswith(".env.") and norm != ".env.example"):
            findings.append(f"[TRACKED_ENV_FILE] {rel}")

    candidates = git_list_files(["ls-files", "--cached", "--others", "--exclude-standard"])
    scanned = 0
    for rel in candidates:
        path = REPO_ROOT / rel
        if not path.is_file() or path.suffix.lower() in BINARY_EXTS:
            continue
        raw = path.read_bytes()
        if b"\x00" in raw:
            continue
        text = raw.decode("utf-8", errors="replace")
        scanned += 1

        for lineno, line in enumerate(text.splitlines(), start=1):
            m_ip = PRIVATE_IPV4_RE.search(line)
            if m_ip:
                findings.append(f"[PRIVATE_IP] {rel}:{lineno} matched {m_ip.group(0)}")
            m_ts = TS_NET_RE.search(line)
            if m_ts:
                findings.append(f"[TAILSCALE_HOST] {rel}:{lineno} matched {m_ts.group(0)}")
            m_gmail = PERSONAL_GMAIL_RE.search(line)
            if m_gmail:
                findings.append(f"[PERSONAL_EMAIL] {rel}:{lineno} matched {m_gmail.group(0)}")
            for m_mac in MAC_USER_PATH_RE.finditer(line):
                user = m_mac.group(1)
                if not is_allowed_user(user):
                    findings.append(f"[HARDCODED_MAC_USER] {rel}:{lineno} user={user}")
            for m_win in WIN_USER_PATH_RE.finditer(line):
                user = m_win.group(1)
                if not is_allowed_user(user):
                    findings.append(f"[HARDCODED_WIN_USER] {rel}:{lineno} user={user}")
            for dash in FORBIDDEN_DASHES:
                if dash in line:
                    code = f"U+{ord(dash):04X}"
                    findings.append(f"[FORBIDDEN_DASH] {rel}:{lineno} contains {code}")

    if findings:
        print(f"[FAIL] Repo hygiene check found {len(findings)} issue(s) across {scanned} file(s):")
        for item in findings:
            print(f"  - {item}")
        return 1

    print(f"[OK] Repo hygiene passed: 0 issues across {scanned} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
