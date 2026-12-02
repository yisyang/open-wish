import json
from pathlib import Path
import tempfile

from openwish.repository import git
from openwish.storage import read_json, write_json

from tests.support import ProjectCase


class FactoryTests(ProjectCase):
    def setUp(self):
        super().setUp()
        evidence = tempfile.TemporaryDirectory()
        self.addCleanup(evidence.cleanup)
        self.decision = Path(evidence.name) / "decision.json"
        self.set_factory(True)
        self.fixture()

    def set_factory(self, enabled):
        config = self.root / "openwish/config.json"
        write_json(config, {**read_json(config), "factory_closure": enabled})

    def commit(self, title):
        git(self.root, "-c", "user.name=Factory Tests", "-c", "user.email=tests@example.com",
            "-c", "commit.gpgsign=false", "commit", "-qm", title, "--allow-empty")

    def reviewed_candidate(self):
        git(self.root, "init", "-q")
        git(self.root, "add", ".")
        self.commit("Candidate")
        self.finish_tasks()
        self.review()
        return json.loads(self.cli("factory-handoff", "C-001").stdout)

    def write_decision(self, handoff, **overrides):
        record = {"candidate": handoff["candidate"], "handoff_sha256": handoff["handoff_sha256"],
                  "verdict": "accept", "policy": "policy@1", "verifier": "verification-runner",
                  "evidence": "evidence/run-1", "decision": "decision/run-1", **overrides}
        write_json(self.decision, record)
        return record

    def close(self, *, success=True):
        return self.cli("close", "C-001", "--by", "factory", "--decision", str(self.decision), success=success)

    def test_factory_handoff_and_decision_round_trip_through_closure(self):
        handoff = self.reviewed_candidate()
        self.assertEqual(handoff["candidate"], git(self.root, "rev-parse", "HEAD").decode().strip())
        self.assertEqual(handoff["affected"], ["N-001"])
        self.assertEqual(handoff["checks"], ["Representative reconciliation: passed"])
        decision = self.write_decision(handoff)
        self.close()
        closed = self.project()["changes"]["C-001"]["meta"]
        self.assertEqual(closed["closed_by"], "factory")
        self.assertEqual(closed["factory_acceptance"], decision)
        self.assertIn(decision["decision"], self.cli("summary", "C-001").stdout)
        self.close()
        self.assertEqual(self.project()["changes"]["C-001"]["meta"], closed)
        self.write_decision(handoff, decision="decision/other-run")
        self.assertIn("is closed", self.close(success=False).stderr)
        self.cli("clean", "C-001")
        self.assertTrue(self.decision.is_file())
        self.assertIn("N-001", self.project()["needs"])

    def test_refuses_dirty_candidate_and_decision_for_another_commit(self):
        handoff = self.reviewed_candidate()
        self.write_decision(handoff)
        untracked = self.root / "untracked.py"
        untracked.write_text("# Uncommitted input\n")
        self.assertIn("requires a clean candidate", self.close(success=False).stderr)
        untracked.unlink()
        self.commit("New commit, same product")
        self.assertIn("does not match the current candidate and review", self.close(success=False).stderr)
        self.assertEqual(self.project()["changes"]["C-001"]["meta"]["status"], "review")

    def test_refuses_old_decision_after_review_changes(self):
        handoff = self.reviewed_candidate()
        self.write_decision(handoff)
        self.review()
        self.assertIn("does not match the current candidate and review", self.close(success=False).stderr)

    def test_requires_a_fresh_review_and_an_accepting_decision(self):
        handoff = self.reviewed_candidate()
        missing = self.cli("close", "C-001", "--by", "factory", success=False)
        self.assertIn("Factory acceptance needs", missing.stderr)
        self.write_decision(handoff, verdict="reject")
        self.assertIn("requires an accept verdict", self.close(success=False).stderr)
        self.write_decision(handoff)
        (self.root / "app.py").write_text("def export():\n    return None\n")
        git(self.root, "add", "app.py")
        self.commit("Different implementation")
        self.assertIn("Review is stale", self.close(success=False).stderr)
        self.assertIn("Review is stale", self.cli("factory-handoff", "C-001", success=False).stderr)

    def test_factory_requires_a_committed_git_candidate(self):
        self.finish_tasks()
        self.review()
        report = self.cli("factory-handoff", "C-001", success=False)
        self.assertIn("requires a Git repository with a committed candidate", report.stderr)

    def test_factory_acceptance_is_off_unless_the_project_opts_in(self):
        handoff = self.reviewed_candidate()
        self.write_decision(handoff)
        self.set_factory(False)
        git(self.root, "add", ".")
        self.commit("Opt out")
        for args in (("factory-handoff", "C-001"),
                     ("close", "C-001", "--by", "factory", "--decision", str(self.decision))):
            self.assertIn("Factory acceptance is off", self.cli(*args, success=False).stderr)
        self.assertEqual(self.project()["changes"]["C-001"]["meta"]["status"], "review")
        self.set_factory("yes")
        self.assertIn("factory_closure must be true or false", self.cli("check", success=False).stdout)
