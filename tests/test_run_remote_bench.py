from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "harness" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import run_remote_bench  # noqa: E402


class TestRunRemoteBench(unittest.TestCase):
    def test_load_dotenv_parses_values_and_ignores_comments(self) -> None:
        content = "\n".join(
            [
                "# comment line",
                "",
                "MAC_SSH_HOST=example-host.local",
                'MAC_SSH_USER="demo"',
                "MAC_SSH_PORT='2222'",
                "EMPTY_KEY=",
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            env_path.write_text(content, encoding="utf-8")
            loaded = run_remote_bench.load_dotenv(env_path)

        self.assertEqual(loaded["MAC_SSH_HOST"], "example-host.local")
        self.assertEqual(loaded["MAC_SSH_USER"], "demo")
        self.assertEqual(loaded["MAC_SSH_PORT"], "2222")
        self.assertEqual(loaded["EMPTY_KEY"], "")

    def test_build_ssh_base_rejects_placeholder_host(self) -> None:
        with self.assertRaises(ValueError):
            run_remote_bench.build_ssh_base({"MAC_SSH_HOST": "<MAC_SSH_HOST>"})

    def test_build_ssh_base_includes_port_and_identity(self) -> None:
        cmd = run_remote_bench.build_ssh_base(
            {
                "MAC_SSH_HOST": "203.0.113.10",
                "MAC_SSH_USER": "bench",
                "MAC_SSH_PORT": "2222",
                "MAC_SSH_IDENTITY_FILE": "/tmp/id_test",
            }
        )
        self.assertEqual(cmd[0], "ssh")
        self.assertIn("2222", cmd)
        self.assertIn("-i", cmd)
        self.assertIn("/tmp/id_test", cmd)
        self.assertEqual(cmd[-1], "bench@203.0.113.10")


if __name__ == "__main__":
    unittest.main()
