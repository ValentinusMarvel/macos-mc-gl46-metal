from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLONE_SCRIPT = REPO_ROOT / "harness" / "scripts" / "clone_isolated_instance.sh"


def find_working_bash() -> str | None:
    candidates: list[str] = []
    if os.name == "nt":
        git_bash = Path(r"C:\Program Files\Git\bin\bash.exe")
        if git_bash.exists():
            candidates.append(str(git_bash))
    found = shutil.which("bash")
    if found and found not in candidates:
        candidates.append(found)
    for cand in candidates:
        try:
            proc = subprocess.run([cand, "-c", "echo ok"], capture_output=True, text=True, timeout=5)
            if proc.returncode == 0 and proc.stdout.strip() == "ok":
                return cand
        except (OSError, subprocess.SubprocessError):
            continue
    return None


BASH_BIN = find_working_bash()


@unittest.skipIf(BASH_BIN is None, "No working bash binary available on this host")
class TestCloneIsolatedInstance(unittest.TestCase):
    def _run_clone(self, *args: str) -> subprocess.CompletedProcess[str]:
        assert BASH_BIN is not None
        return subprocess.run(
            [BASH_BIN, str(CLONE_SCRIPT), *args],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

    def test_help_flag(self) -> None:
        res = self._run_clone("--help")
        self.assertEqual(res.returncode, 0)
        self.assertIn("clone_isolated_instance.sh", res.stdout)

    def test_refuses_identical_source_and_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = self._run_clone("--instances-dir", tmp, "--source", "same", "--target", "same")
        self.assertEqual(res.returncode, 2)

    def test_refuses_missing_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = self._run_clone("--instances-dir", tmp, "--source", "missing", "--target", "lab")
        self.assertEqual(res.returncode, 1)

    def test_dry_run_on_valid_instance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "create"
            (src / "mods").mkdir(parents=True)
            (src / "options.txt").write_text("renderDistance:10\n", encoding="utf-8")
            res = self._run_clone(
                "--instances-dir", tmp, "--source", "create", "--target", "lab", "--dry-run"
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("[DRY-RUN]", res.stdout)
            self.assertFalse((Path(tmp) / "lab").exists())

    def test_clone_creates_marker_and_blocks_overwrite_without_force(self) -> None:
        if os.name == "nt":
            # Windows Git Bash may lack rsync for the non-APFS fallback.
            if shutil.which("rsync") is None:
                self.skipTest("rsync not available in Windows Git Bash environment")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "create"
            (src / "mods").mkdir(parents=True)
            (src / "options.txt").write_text("renderDistance:10\n", encoding="utf-8")
            res = self._run_clone("--instances-dir", tmp, "--source", "create", "--target", "lab")
            self.assertEqual(res.returncode, 0, res.stderr)
            marker_path = Path(tmp) / "lab" / ".oss-lab-marker.json"
            self.assertTrue(marker_path.exists())
            marker = json.loads(marker_path.read_text(encoding="utf-8"))
            self.assertTrue(marker["isolated_lab"])
            self.assertFalse(marker["launcher_registry_modified"])

            second = self._run_clone(
                "--instances-dir", tmp, "--source", "create", "--target", "lab"
            )
            self.assertEqual(second.returncode, 1)


if __name__ == "__main__":
    unittest.main()
