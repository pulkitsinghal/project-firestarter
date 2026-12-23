"""The canonical narration/caption style guide stays single-sourced and public-safe.

Adopting projects link to the guide's URL on master, so it must stay at its
published path, agree with the machine-readable audio spec the scripts read,
carry no generator tokens or private links, and stamp cleanly with the
kokoro_warm add-on enabled.
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "addons" / "kokoro_warm" / "common" / "docs"
GUIDE = DOCS / "NARRATION_CAPTION_STYLE_GUIDE.md"
VOICE = DOCS / "NARRATION_VOICE_STANDARD.md"
SPEC = ROOT / "addons" / "kokoro_warm" / "common" / "scripts" / "narration-audio.spec.json"


class NarrationStyleGuideContract(unittest.TestCase):
    def setUp(self):
        self.guide = GUIDE.read_text(encoding="utf-8")
        self.spec = json.loads(SPEC.read_text(encoding="utf-8"))

    def test_guide_values_match_machine_spec(self):
        spec = self.spec
        expected = [
            spec["voiceBrand"],
            f"`{spec['voiceId']}`",
            f"`{spec['voiceModel']}`",
            f"`{spec['voiceSpeed']:.1f}`",
            f"{spec['atempoMin']:.2f} to {spec['atempoMax']:.2f}",
            f"{spec['sampleRate'] // 1000} kHz",
            f"{spec['integratedLufs']} LUFS",
            f"{spec['truePeakCeilingDbtp']} dBTP",
        ]
        for needle in expected:
            with self.subTest(value=needle):
                self.assertIn(needle, self.guide)
        self.assertEqual(spec["channels"], 1)
        self.assertIn("mono", self.guide)

    def test_guide_is_versioned_and_covers_required_sections(self):
        self.assertRegex(self.guide, r"\*\*Version \d+\.\d+\.\d+\.\*\*")
        for heading in (
            "## 1. Voice and audio master",
            "## 2. Writing the narration",
            "## 3. Captions and visual choreography",
            "## 4. Searchable, bidirectional transcript",
            "## 5. Shared engineering contract",
            "## 6. Release acceptance",
            "## 7. Context profiles",
        ):
            with self.subTest(heading=heading):
                self.assertIn(heading, self.guide)
        for rule in (
            "caption strip outside the media",
            "pop-in overlay",
            "non-color cue",
            "final decoded",
            "reduced-motion",
            "No duplicated renderer",
            "stable beat ID",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, self.guide)

    def test_guide_is_public_safe_and_token_free(self):
        self.assertNotIn("{{", self.guide, "the canonical URL must read cleanly")
        self.assertNotIn("\u2014", self.guide, "house style: no em dashes")
        for url in re.findall(r"https://github\.com/[^\s)]+", self.guide):
            with self.subTest(url=url):
                self.assertTrue(
                    url.startswith("https://github.com/pulkitsinghal/project-firestarter/"),
                    "public guide may only link to the public Firestarter repo on GitHub",
                )

    def test_component_doc_defers_to_guide(self):
        voice = VOICE.read_text(encoding="utf-8")
        self.assertIn("(NARRATION_CAPTION_STYLE_GUIDE.md)", voice)
        self.assertIn("the style guide wins", voice)
        self.assertNotIn("**Delivery:**", voice, "editorial rules live in the guide only")

    def test_guide_stamps_and_passes_docs_check(self):
        values = ROOT / "examples" / "fastapi-next.answers.json"
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "stamped"
            subprocess.run(
                [sys.executable, "-B", str(ROOT / "bin" / "generate.py"),
                 "--values", str(values), "--output", str(out),
                 "--set", "include_kokoro_warm=yes"],
                check=True, stdout=subprocess.DEVNULL, timeout=120,
            )
            stamped = out / "docs" / "NARRATION_CAPTION_STYLE_GUIDE.md"
            self.assertEqual(stamped.read_text(encoding="utf-8"), self.guide)
            subprocess.run(["git", "init", "-q"], cwd=out, check=True)
            subprocess.run(["git", "add", "-A"], cwd=out, check=True)
            result = subprocess.run(
                ["bash", "scripts/check-docs.sh"], cwd=out, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
                timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
