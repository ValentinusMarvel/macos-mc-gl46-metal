from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "harness" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import mac_diag  # noqa: E402


SAMPLE_IOREG = (
    '  "PerformanceStatistics" = {'
    '"Device Utilization %"=77,'
    '"Renderer Utilization %"=74,'
    '"Tiler Utilization %"=73,'
    '"In use system memory"=1610612736,'
    '"Alloc system memory"=2818572288'
    "}"
)


class TestMacDiag(unittest.TestCase):
    def test_parse_ioreg_gpu_sample(self) -> None:
        with patch.object(mac_diag, "run_cmd", return_value=(0, SAMPLE_IOREG, "")):
            sample = mac_diag.parse_ioreg_gpu_sample()

        self.assertEqual(sample["device_utilization_pct"], 77)
        self.assertEqual(sample["renderer_utilization_pct"], 74)
        self.assertEqual(sample["tiler_utilization_pct"], 73)
        self.assertEqual(sample["in_use_system_memory_mb"], 1536.0)
        self.assertEqual(sample["alloc_system_memory_mb"], 2688.0)

    def test_parse_ioreg_handles_failure(self) -> None:
        with patch.object(mac_diag, "run_cmd", return_value=(127, "", "command not found: ioreg")):
            sample = mac_diag.parse_ioreg_gpu_sample()

        self.assertIn("error", sample)

    def test_scan_latest_log_extracts_markers(self) -> None:
        log_text = "\n".join(
            [
                "[Render thread/INFO]: OpenGL version: 4.1 Metal - 89.4",
                "[Render thread/INFO]: GL_RENDERER: Apple M4",
                "[Render thread/INFO]: Active backend: colorwheel:instancing",
                "[Render thread/INFO]: Is OIT supported: false",
                "[Render thread/INFO]: Using IrisRenderSystem$DSAUnsupported",
                "[Render thread/ERROR]: GLSL compile error in test.fsh",
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "latest.log"
            log_path.write_text(log_text, encoding="utf-8")
            result = mac_diag.scan_latest_log(log_path)

        self.assertTrue(result["found"])
        self.assertEqual(result["shader_error_count"], 1)
        self.assertTrue(any("colorwheel:instancing" in line for line in result["backend_lines"]))
        self.assertTrue(any("Is OIT supported: false" in line for line in result["oit_lines"]))
        self.assertTrue(any("DSAUnsupported" in line for line in result["dsa_lines"]))

    def test_render_markdown_includes_sections(self) -> None:
        report = {
            "label": "unit_test_run",
            "timestamp_utc": "2026-01-01T00:00:00+00:00",
            "system": {
                "macos_product": "macOS",
                "macos_version": "15.8.3",
                "macos_build": "24H241",
                "arch": "arm64",
                "uptime": "up 10 mins",
                "memory_free_pct": 88,
                "swap_usage_raw": "vm.swapusage: total = 0.00M",
                "thermal_warning_detected": False,
            },
            "gpu": {
                "summary": {
                    "device_utilization_pct": {"min": 75, "avg": 77.0, "max": 79},
                }
            },
            "jfr": {
                "pid": 4242,
                "native_method_samples": {
                    "total_samples": 35,
                    "top": [{"method": "GL15C.nglBufferSubData", "samples": 13, "pct": 37.1}],
                },
            },
            "log_scan": {
                "found": True,
                "shader_error_count": 0,
                "backend_lines": ["colorwheel:indirect"],
                "oit_lines": ["Is OIT supported: true"],
                "dsa_lines": [],
            },
        }
        md = mac_diag.render_markdown(report)
        self.assertIn("# Benchmark Report: unit_test_run", md)
        self.assertIn("`77.0`", md)
        self.assertIn("GL15C.nglBufferSubData", md)
        self.assertIn("colorwheel:indirect", md)


if __name__ == "__main__":
    unittest.main()
