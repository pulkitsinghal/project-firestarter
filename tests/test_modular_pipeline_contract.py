"""Stamp and execute the opt-in pipeline contracts without real provider data."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANES = (
    ("release_receipt", "test_receipt.py", "."),
    ("vendor_events", "test_replay.py", "."),
    ("practical_calibration", "test_calibration.py", "tests"),
    ("usage_events", "test_contract.py", "."),
)


class ModularPipelineContract(unittest.TestCase):
    def run_local(self, args, cwd):
        env = dict(os.environ)
        env.pop("FIRESTARTER_PRIVATE", None)
        env["PYTHONPATH"] = str(cwd / "tools")
        result = subprocess.run(
            [sys.executable, "-B", *args], cwd=cwd, env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            check=False, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_every_stack_defaults_off_and_opt_in_tests_execute(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            for values in sorted((ROOT / "examples").glob("*.answers.json")):
                for enabled in (False, True):
                    with self.subTest(stack=values.name, enabled=enabled):
                        generated = out / f"{values.stem}-{enabled}"
                        flags = [
                            arg for lane, _, _ in LANES
                            for arg in ("--set", f"include_{lane}=yes")
                        ] if enabled else []
                        self.run_local([
                            str(ROOT / "bin/generate.py"), "--values", str(values),
                            "--output", str(generated), *flags,
                        ], ROOT)
                        for lane, pattern, tests_dir in LANES:
                            module = generated / "tools" / lane
                            self.assertEqual(module.is_dir(), enabled)
                            if enabled:
                                guide = generated / "docs/USAGE_EVENTS.md" if lane == "usage_events" else module / "README.md"
                                self.assertTrue(guide.is_file(), guide)
                                if lane == "usage_events":
                                    self.run_local(["-m", "unittest", "tools.usage_events.test_contract"], generated)
                                    continue
                                self.run_local([
                                    "-m", "unittest", "discover",
                                    "-s", str(module / tests_dir), "-p", pattern,
                                ], generated)
