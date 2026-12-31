"""Offline tests of PR #4's reusable project contract and command runner."""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from devops import run


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.config = run.load_config()

    def load(self, config):
        """Load an isolated config without changing the tracked project."""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "project.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            return run.load_config(path)

    def test_default_configuration(self):
        self.assertEqual(self.config["schema_version"], 1)
        self.assertEqual(set(self.config["tasks"]), set(run.ORDER))

    def test_required_gate_cannot_be_missing(self):
        del self.config["tasks"]["unit"]
        with self.assertRaises(run.GateError):
            self.load(self.config)

    def test_required_gate_cannot_be_null_or_empty(self):
        for value in (None, []):
            with self.subTest(value=value):
                config = copy.deepcopy(self.config)
                config["tasks"]["unit"] = value
                with self.assertRaises(run.GateError):
                    self.load(config)

    def test_invalid_command_is_rejected(self):
        for value in ("pytest", [["python3", ""]], [[1]], [[]]):
            with self.subTest(value=value):
                config = copy.deepcopy(self.config)
                config["tasks"]["unit"] = value
                with self.assertRaises(run.GateError):
                    self.load(config)

    def test_optional_skip_requires_reason(self):
        self.config["optional_gate_reasons"].pop("typecheck")
        with self.assertRaises(run.GateError):
            self.load(self.config)

    def test_optional_gate_can_be_configured(self):
        self.config["tasks"]["typecheck"] = [[sys.executable, "-c", "pass"]]
        self.config["optional_gate_reasons"].pop("typecheck")
        self.assertIsNotNone(self.load(self.config)["tasks"]["typecheck"])

    def test_invalid_artifact_path_is_rejected(self):
        self.config["artifact"] = "../app.pyz"
        with self.assertRaises(run.GateError):
            self.load(self.config)

    def test_invalid_schema_is_rejected(self):
        for value in (2, True, "1"):
            with self.subTest(value=value):
                config = copy.deepcopy(self.config)
                config["schema_version"] = value
                with self.assertRaises(run.GateError):
                    self.load(config)

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "project.json"
            path.write_text('{"schema_version": 1, "schema_version": 2}')
            with self.assertRaises(run.GateError):
                run.load_config(path)

    def test_commands_come_from_configuration(self):
        # Use a real subprocess, but write its output only in a temporary folder.
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "marker.txt"
            argv = [
                sys.executable, "-c",
                "from pathlib import Path; import sys; Path(sys.argv[1]).write_text('configured')",
                str(output),
            ]
            self.config["tasks"]["setup"] = [argv]
            config = self.load(self.config)
            run.run_task(config, "setup")
            self.assertEqual(output.read_text(), "configured")

    def test_optional_gate_is_not_executed(self):
        with patch.object(run, "run_commands") as execute:
            run.run_task(self.config, "typecheck")
            execute.assert_not_called()

    def test_failed_command_stops_remaining_commands(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / "unexpected.txt"
            argvs = [
                [sys.executable, "-c", "raise SystemExit(7)"],
                [sys.executable, "-c", "from pathlib import Path; import sys; Path(sys.argv[1]).touch()", str(marker)],
            ]
            with self.assertRaises(subprocess.CalledProcessError):
                run.run_commands(argvs, "example")
            self.assertFalse(marker.exists())

    def test_quality_stops_at_first_failed_gate(self):
        with patch.object(run, "run_task", side_effect=[None, run.GateError("failed")]) as task:
            with self.assertRaises(run.GateError):
                run.quality(self.config)
            self.assertEqual([call.args[1] for call in task.call_args_list], ["setup", "format"])

    def test_cli_reports_nonzero_for_a_failed_gate(self):
        self.config["tasks"]["setup"] = [[sys.executable, "-c", "raise SystemExit(7)"]]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "project.json"
            path.write_text(json.dumps(self.config))
            result = subprocess.run(
                [sys.executable, str(run.ROOT / "devops/run.py"), "--config", str(path), "setup"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Gate failed", result.stderr)


if __name__ == "__main__":
    unittest.main()
