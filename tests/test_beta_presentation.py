# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
BETA = ROOT / "free-games-beta"

@unittest.skipUnless(BETA.exists(), "Beta is maintained on its own branch")
class BetaPresentationTests(unittest.TestCase):
    def test_all_options_translated(self):
        config = yaml.safe_load((BETA / "config.yaml").read_text())
        labels = yaml.safe_load((BETA / "translations/en.yaml").read_text())
        self.assertEqual(set(labels["configuration"]), set(config["schema"]))
        self.assertEqual(set(labels["configuration"]), set(config["options"]))
        self.assertEqual(set(labels["network"]), set(config["ports"]))
        for key, setting in labels["configuration"].items():
            self.assertTrue(setting["name"].strip(), key)
            self.assertIn("restart", setting["description"].lower(), key)
            self.assertTrue(setting["description"].strip(), key)
        for key, description in labels["network"].items():
            self.assertTrue(description.strip(), key)

    def test_documentation_covers_options(self):
        config = yaml.safe_load((BETA / "config.yaml").read_text())
        docs = (BETA / "DOCS.md").read_text()
        for key in (*config["options"], *config["ports"]):
            self.assertIn(key, docs)
        for path in (ROOT / "README.md", ROOT / "VALIDATION.md", ROOT / "RELEASE_CHECKLIST.md",
                     BETA / "README.md", BETA / "CHANGELOG.md"):
            self.assertTrue(path.read_text().strip(), str(path))

    def test_fab_notification_categories(self):
        class BlueprintLoader(yaml.SafeLoader):
            pass
        BlueprintLoader.add_constructor("!input", lambda loader, node: loader.construct_scalar(node))
        blueprint = yaml.load((ROOT / "home-assistant/free_games_notifications.yaml").read_text(),
                              Loader=BlueprintLoader)
        for category, suffix in (("login", "login"), ("check_error", "check"), ("claim_error", "claim")):
            trigger = next(t for t in blueprint["trigger"] if t["id"] == category)
            expected = {f"sensor.free_games_beta_{store}_{suffix}"
                        for store in ("epic", "steam", "gog", "indiegala", "prime", "fab")}
            self.assertEqual(set(trigger["entity_id"]), expected)

    def test_new_run_categories_preserve_existing_alerts(self):
        class BlueprintLoader(yaml.SafeLoader):
            pass
        BlueprintLoader.add_constructor("!input",lambda loader,node:loader.construct_scalar(node))
        blueprint=yaml.load((ROOT/"home-assistant/free_games_notifications.yaml").read_text(),Loader=BlueprintLoader)
        options=blueprint["blueprint"]["input"]["category"]["selector"]["select"]["options"]
        self.assertEqual({o["value"] for o in options},{"claims","login","check_error","claim_error","offline","recovered","update","addon_update","checked","worker_attention","run_started","run_finished","overdue","long_run","reliability","storage_error","missing_alarm","source_change","low_space"})
        for category,entity in [("run_started","scheduled_run_started"),("run_finished","scheduled_run_finished")]:
            trigger=next(t for t in blueprint["trigger"] if t["id"]==category)
            self.assertEqual(trigger["entity_id"],f"sensor.free_games_beta_{entity}")
            self.assertIn("to",trigger)

        for category in ("overdue", "long_run", "reliability"):
            trigger=next(t for t in blueprint["trigger"] if t["id"]==category)
            self.assertEqual(trigger["for"],"00:02:00")
            if category == "reliability":
                self.assertEqual(set(trigger["entity_id"]), {f"sensor.free_games_beta_{store}_reliability" for store in ("epic","steam","gog","indiegala","prime","fab")})
            else:
                self.assertEqual(trigger["entity_id"],"sensor.free_games_beta_schedule_status")

        storage=next(t for t in blueprint["trigger"] if t["id"]=="storage_error")
        self.assertEqual(set(storage["entity_id"]),{"sensor.free_games_beta_history_status","sensor.free_games_beta_run_history_status"})
        self.assertEqual(storage["for"],"00:02:00")
        missing=next(t for t in blueprint["trigger"] if t["id"]=="missing_alarm")
        self.assertEqual(missing["entity_id"],"sensor.free_games_beta_schedule_status")
        self.assertEqual(missing["for"],"00:10:00")

        source=next(t for t in blueprint["trigger"] if t["id"]=="source_change")
        self.assertEqual(source["entity_id"],"sensor.free_games_beta_upstream_source_status")
        self.assertEqual(source["attribute"],"last_successful_source_commit")
        low=next(t for t in blueprint["trigger"] if t["id"]=="low_space")
        self.assertEqual(low["entity_id"],"sensor.free_games_beta_local_storage_status")
        self.assertEqual(low["to"],"low_space")
        self.assertEqual(low["for"],"00:02:00")
