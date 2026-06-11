"""
Unit tests for automation modules (no GUI / no FL Studio required).
Tests the logic, imports, and mock behavior.
"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestQAHelpers(unittest.TestCase):
    """Test qa_helpers without real windows"""

    def test_poll_assertion_pass(self):
        from vibe_sound.automation.qa_helpers import poll_assertion
        result = poll_assertion(lambda: True, timeout_s=1, poll_s=0.1, description="always true")
        self.assertTrue(result["ok"])
        self.assertEqual(result["description"], "always true")

    def test_poll_assertion_fail(self):
        from vibe_sound.automation.qa_helpers import poll_assertion
        result = poll_assertion(lambda: False, timeout_s=0.5, poll_s=0.1, description="always false")
        self.assertFalse(result["ok"])
        self.assertIn("timeout_s", result)

    def test_wait_for_window_mock(self):
        from vibe_sound.automation.qa_helpers import wait_for_window
        from vibe_sound.automation.windows_automation import ControlInspector
        
        inspector = ControlInspector(backend="uia")
        # This may find real windows or not - just check it doesn't crash
        result = wait_for_window(inspector, "DefinitelyNotARealWindowXYZ123", timeout_s=0.5, poll_s=0.1)
        self.assertIsNone(result)  # Should timeout and return None


class TestControlInspector(unittest.TestCase):
    """Test ControlInspector basic operations"""

    def test_list_windows(self):
        from vibe_sound.automation.windows_automation import ControlInspector
        inspector = ControlInspector(backend="uia")
        windows = inspector.refresh_and_list_windows()
        self.assertIsInstance(windows, list)
        # We should find at least some windows (desktop always has windows)
        self.assertGreater(len(windows), 0)

    def test_select_nonexistent_window(self):
        from vibe_sound.automation.windows_automation import ControlInspector
        inspector = ControlInspector(backend="uia")
        result = inspector.select_application_window(title="NonExistentWindowXYZ999")
        self.assertFalse(result)

    def test_capture_without_window(self):
        from vibe_sound.automation.windows_automation import ControlInspector
        inspector = ControlInspector(backend="uia")
        result = inspector.capture_window_screenshot()
        self.assertIsNone(result)


class TestFLStudioAutomationMock(unittest.TestCase):
    """Test FLStudioAutomation with mocked dependencies"""

    @patch("vibe_sound.automation.fl_studio_automation.subprocess.Popen")
    def test_launch(self, mock_popen):
        from vibe_sound.automation.fl_studio_automation import FLStudioAutomation
        fl = FLStudioAutomation(executable_path=r"C:\Fake\FL.exe")
        result = fl.launch()
        self.assertTrue(result)
        mock_popen.assert_called_once()

    def test_is_connected_initially(self):
        from vibe_sound.automation.fl_studio_automation import FLStudioAutomation
        fl = FLStudioAutomation()
        self.assertFalse(fl.is_connected())

    def test_qa_report_disconnected(self):
        from vibe_sound.automation.fl_studio_automation import FLStudioAutomation
        fl = FLStudioAutomation()
        report = fl.get_qa_report(verdict="FAIL", notes="test")
        self.assertEqual(report["verdict"], "FAIL")
        self.assertEqual(report["app"], "FL Studio")


class TestFLStudioController(unittest.TestCase):
    """Test FLStudioController with UIA backend"""

    def test_controller_init_uia(self):
        from vibe_sound.fl_controller.fl_studio_api import FLStudioController
        ctrl = FLStudioController(
            executable_path=r"C:\Fake\FL.exe",
            backend="uia"
        )
        self.assertEqual(ctrl.backend, "uia")

    def test_controller_init_legacy(self):
        from vibe_sound.fl_controller.fl_studio_api import FLStudioController
        ctrl = FLStudioController(
            executable_path=r"C:\Fake\FL.exe",
            backend="legacy"
        )
        self.assertEqual(ctrl.backend, "legacy")

    def test_mock_preset_apply(self):
        from vibe_sound.fl_controller.fl_studio_api import FLStudioAPIMock
        mock = FLStudioAPIMock()
        result = mock.apply_preset(1, {"chain": ["Pro-Q 3"]})
        self.assertTrue(result)

    def test_db_conversion(self):
        from vibe_sound.fl_controller.fl_studio_api import FLStudioController
        ctrl = FLStudioController(r"C:\Fake\FL.exe", backend="uia")
        self.assertAlmostEqual(ctrl._db_to_linear(-60), 0.0)
        self.assertAlmostEqual(ctrl._db_to_linear(0), 1.0)


class TestPresetBuilder(unittest.TestCase):
    """Test PresetBuilder templates"""

    def test_create_preset_from_template(self):
        from vibe_sound.preset_builder.builder import PresetBuilder
        builder = PresetBuilder(presets_dir="test_presets")
        preset = builder.create_preset_from_template("rock_guitar", "guitar", "rock")
        self.assertIsNotNone(preset)
        self.assertEqual(preset.instrument, "guitar")
        self.assertEqual(preset.style, "rock")
        self.assertGreater(len(preset.plugins), 0)

    def test_create_preset_from_ai_response(self):
        from vibe_sound.preset_builder.builder import PresetBuilder
        builder = PresetBuilder(presets_dir="test_presets")
        ai_response = {
            "chain": [
                {"name": "Pro-Q 3"},
                {"name": "Saturn 2"}
            ],
            "settings": {
                "Pro-Q 3": {"low_gain": -2.0},
                "Saturn 2": {"drive": 25.0}
            },
            "reasoning": "Test preset"
        }
        preset = builder.create_preset_from_ai_response(
            ai_response, name="test_preset", instrument="guitar", style="test"
        )
        self.assertIsNotNone(preset)
        self.assertEqual(len(preset.plugins), 2)


class TestConfig(unittest.TestCase):
    """Test configuration"""

    def test_defaults(self):
        from vibe_sound.utils.config import Config
        config = Config(config_path="nonexistent_config.yaml")
        self.assertEqual(config.get("app.name"), "Vibe Sound Production")
        self.assertEqual(config.get("fl_studio.backend"), "uia")

    def test_dot_notation(self):
        from vibe_sound.utils.config import Config
        config = Config(config_path="nonexistent_config.yaml")
        self.assertEqual(config.get("ai.provider"), "kimi")


class TestScanner(unittest.TestCase):
    """Test VST Scanner"""

    def test_scan_empty_paths(self):
        from vibe_sound.vst_scanner.scanner import VSTScanner
        scanner = VSTScanner({"scan_paths": [], "file_extensions": [".dll"]})
        plugins = scanner.scan()
        self.assertEqual(len(plugins), 0)

    def test_detect_manufacturer(self):
        from vibe_sound.vst_scanner.scanner import VSTScanner
        scanner = VSTScanner({})
        self.assertEqual(scanner._detect_manufacturer("FabFilter Pro-Q 3"), "FabFilter")
        self.assertEqual(scanner._detect_manufacturer("Unknown Plugin"), "Unknown")


if __name__ == "__main__":
    unittest.main(verbosity=2)
