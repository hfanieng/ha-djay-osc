"""Check repository conventions without installing Home Assistant."""

import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "djay_osc"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class IntegrationLayoutTests(unittest.TestCase):
    def test_hacs_layout(self):
        folders = [p for p in COMPONENT.parent.iterdir() if (p / "manifest.json").is_file()]
        self.assertEqual(folders, [COMPONENT])
        manifest = read_json(COMPONENT / "manifest.json")
        self.assertEqual(manifest["domain"], COMPONENT.name)
        self.assertEqual(manifest["name"], read_json(ROOT / "hacs.json")["name"])
        for key in ("version", "documentation", "issue_tracker", "codeowners"):
            self.assertTrue(manifest[key])
        self.assertTrue(manifest["config_flow"])

    def test_english_setup_form(self):
        strings = read_json(COMPONENT / "strings.json")
        self.assertEqual(strings, read_json(COMPONENT / "translations/en.json"))
        self.assertIn("port", strings["config"]["step"]["user"]["data"])

    def test_python_syntax(self):
        for name in ("__init__.py", "config_flow.py", "const.py"):
            path = COMPONENT / name
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
