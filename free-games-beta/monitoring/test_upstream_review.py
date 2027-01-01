# SPDX-License-Identifier: GPL-3.0-only
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from review_upstream import review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "wxt-dev-wxt").mkdir()
        self.package = self.root / "wxt-dev-wxt/package.json"
        self.package.write_text(json.dumps({"version": "4.4.2"}))
        self.lock = {"version": "4.4.2", "commit": "a"*40, "overlay_revision": 23}

    def run_review(self, commit="a"*40, baseline=False, dirty=False, modified=False, fail=False):
        with patch("review_upstream.git", side_effect=["dirty" if dirty else "", commit, "changed" if modified else ""]), \
             patch("review_upstream.plan", side_effect=ValueError("anchor drift") if fail else None, return_value={"x":"y"}) as plan:
            result = review(self.root, self.lock, baseline=baseline)
            if dirty or (baseline and commit != self.lock["commit"]):
                plan.assert_not_called()
            return result

    def test_pinned_baseline(self):
        result = self.run_review(baseline=True)
        self.assertEqual(result["status"], "anchors_pass")
        self.assertTrue(result["same_commit"])

    def test_different_commit_same_version_requires_review(self):
        result = self.run_review(commit="b"*40)
        self.assertEqual(result["status"], "anchors_pass")
        self.assertEqual(result["reason"], "different_source_requires_review")
        self.assertFalse(result["same_commit"])

    def test_baseline_mismatch(self):
        self.assertEqual(self.run_review(commit="b"*40, baseline=True)["reason"], "baseline_commit_mismatch")

    def test_pin_version_mismatch(self):
        self.package.write_text('{"version":"5.0.0"}')
        self.assertEqual(self.run_review(baseline=True)["status"], "review_required")

    def test_new_version_not_automatically_approved(self):
        self.package.write_text('{"version":"5.0.0"}')
        result = self.run_review(commit="b"*40)
        self.assertEqual(result["reason"], "different_source_requires_review")
        self.assertEqual(result["source_version"], "5.0.0")

    def test_dirty(self):
        self.assertEqual(self.run_review(dirty=True)["reason"], "checkout_not_clean")

    def test_changed_checkout(self):
        self.assertEqual(self.run_review(modified=True)["reason"], "checkout_modified")

    def test_anchor_drift(self):
        self.assertEqual(self.run_review(fail=True)["status"], "review_required")

    def test_invalid_version(self):
        self.package.write_text('{"version":"not a version"}')
        self.assertEqual(self.run_review()["reason"], "unsupported_package_version")
