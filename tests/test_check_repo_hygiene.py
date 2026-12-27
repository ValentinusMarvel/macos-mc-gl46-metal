from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "harness" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import check_repo_hygiene as hygiene  # noqa: E402


class TestCheckRepoHygiene(unittest.TestCase):
    def test_private_ipv4_detection(self) -> None:
        # Constructed dynamically so this test file stays clean under hygiene scanning.
        lan_ip = ".".join(["192", "168", "10", "5"])
        cgnat_ip = ".".join(["100", "80", "1", "2"])
        public_doc_ip = ".".join(["203", "0", "113", "7"])

        self.assertIsNotNone(hygiene.PRIVATE_IPV4_RE.search(lan_ip))
        self.assertIsNotNone(hygiene.PRIVATE_IPV4_RE.search(cgnat_ip))
        self.assertIsNone(hygiene.PRIVATE_IPV4_RE.search(public_doc_ip))

    def test_tailscale_and_gmail_detection(self) -> None:
        ts_host = "box-01" + ".tailnet-demo." + "ts" + ".net"
        personal_mail = "alice.example" + "@" + "gmail" + ".com"
        noreply_mail = "123+demo@users.noreply.github.com"

        self.assertIsNotNone(hygiene.TS_NET_RE.search(ts_host))
        self.assertIsNone(hygiene.TS_NET_RE.search("*" + ".ts" + ".net"))
        self.assertIsNotNone(hygiene.PERSONAL_GMAIL_RE.search(personal_mail))
        self.assertIsNone(hygiene.PERSONAL_GMAIL_RE.search(noreply_mail))

    def test_user_path_placeholders(self) -> None:
        self.assertTrue(hygiene.is_allowed_user("<USER>"))
        self.assertTrue(hygiene.is_allowed_user("runner"))
        self.assertFalse(hygiene.is_allowed_user("alice"))

    def test_mac_and_windows_path_regex(self) -> None:
        mac_sample = "/" + "Users" + "/" + "alice" + "/project"
        win_sample = "C:" + "\\" + "Users" + "\\" + "alice" + "\\project"

        m_mac = hygiene.MAC_USER_PATH_RE.search(mac_sample)
        m_win = hygiene.WIN_USER_PATH_RE.search(win_sample)
        self.assertIsNotNone(m_mac)
        self.assertEqual(m_mac.group(1), "alice")
        self.assertIsNotNone(m_win)
        self.assertEqual(m_win.group(1), "alice")

    def test_forbidden_dash_constants(self) -> None:
        self.assertIn(chr(0x2014), hygiene.FORBIDDEN_DASHES)
        self.assertIn(chr(0x2013), hygiene.FORBIDDEN_DASHES)


if __name__ == "__main__":
    unittest.main()
