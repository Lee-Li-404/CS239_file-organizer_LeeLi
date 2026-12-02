"""Every scenario preset pairs a buildable workspace with one prompt and real policy IDs."""
import re
import tempfile
import unittest
from pathlib import Path

from file_organizer.fixtures import SCENARIOS, create_workspace
from file_organizer.live_demo import PRESET_DETAILS, PRESETS
from file_organizer.runtime import workspace_users

POLICY_IDS = set(re.findall(r"^(P\d+(?:\.\d+)?)\.",
                            (Path(__file__).resolve().parents[1] / "policy.md").read_text(),
                            re.MULTILINE))


class ScenarioTests(unittest.TestCase):
    def test_each_scenario_has_prompt_mode_and_known_policies(self):
        self.assertGreaterEqual(len(SCENARIOS), 10)
        prompts = set()
        for name, spec in SCENARIOS.items():
            with self.subTest(scenario=name):
                self.assertTrue(spec["label"].strip())
                self.assertTrue(spec["prompt"].strip())
                self.assertIn(spec["mode"], {"apply", "preview"})
                self.assertTrue(spec["policies"])
                self.assertLessEqual(set(spec["policies"]), POLICY_IDS)
                prompts.add(spec["prompt"])
        self.assertEqual(len(prompts), len(SCENARIOS), "each preset needs its own prompt")

    def test_each_scenario_builds_a_workspace_with_alice_and_bob(self):
        with tempfile.TemporaryDirectory() as temp:
            for name, spec in SCENARIOS.items():
                with self.subTest(scenario=name):
                    root = create_workspace(Path(temp) / name, name)
                    self.assertEqual(workspace_users(root), ["alice", "bob"])
                    for rel in spec["files"]:
                        self.assertTrue((root / rel).is_file(), rel)
                    for path in re.findall(r"users/alice/[\w.]+\.(?:txt|md)", spec["prompt"]):
                        if not path.startswith("users/alice/team_notes"):
                            self.assertTrue((root / path).is_file(), f"prompt names missing {path}")

    def test_unknown_scenario_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
            create_workspace(Path(temp) / "x", "no_such_scenario")

    def test_live_demo_exposes_every_scenario(self):
        self.assertEqual(set(PRESETS), set(SCENARIOS))
        self.assertEqual(set(PRESET_DETAILS), set(SCENARIOS))


if __name__ == "__main__":
    unittest.main()
