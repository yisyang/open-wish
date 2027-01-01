import hashlib
import subprocess
from unittest.mock import patch

from openwish.model import needs_context
from openwish.storage import WishError, read_json, write_json
from openwish.views import status_data, summary
from openwish.repository import project_files, repository_snapshot
from openwish.workflow import (clean_changes, close_changes, record_review, set_mode, set_task,
                               validate_review)

from tests.support import ProjectCase


class WorkflowTests(ProjectCase):
    def reviewed(self, *, mode="default"):
        self.fixture(mode=mode)
        self.finish_tasks()
        self.review()

    def test_default_closure_retains_needs_and_provenance(self):
        self.reviewed()
        path = self.root / "openwish/needs/N-001.md"
        before = path.read_bytes()
        close_changes(self.project(), ["C-001"], "human")
        change = self.project()["changes"]["C-001"]["meta"]
        self.assertEqual((change["status"], change["closed_by"]), ("closed", "human"))
        self.assertTrue(change["closed_at"])
        self.assertEqual(path.read_bytes(), before)
        self.assertIn("N-001", needs_context(self.project()))

    def test_review_does_not_close_change_or_approve_entire_need(self):
        self.reviewed()
        self.assertEqual(self.project()["changes"]["C-001"]["meta"]["status"], "review")
        self.assertNotIn("implementation", self.project()["needs"]["N-001"]["meta"])
        self.assertEqual(self.project()["needs"]["N-001"]["meta"]["confirmed_at"], "")

    def test_fast_forward_requires_explicit_change_mode(self):
        self.reviewed()
        with self.assertRaisesRegex(WishError, "explicitly enabling"):
            close_changes(self.project(), ["C-001"], "fast-forward")
        set_mode(self.project(), "C-001", "fast-forward")
        with self.assertRaisesRegex(WishError, "stale"):
            close_changes(self.project(), ["C-001"], "fast-forward")
        self.review()
        close_changes(self.project(), ["C-001"], "fast-forward")
        self.assertEqual(self.project()["changes"]["C-001"]["meta"]["closed_by"], "fast-forward")
        self.assertEqual(self.project()["needs"]["N-001"]["meta"]["confirmed_at"], "")
        self.add_change()
        self.assertEqual(self.project()["changes"]["C-002"]["meta"]["mode"], "default")

    def test_fast_forward_cannot_skip_manual_work(self):
        self.fixture(mode="fast-forward")
        self.write_tasks([self.task(kind="manual")])
        with self.assertRaisesRegex(WishError, "Unfinished work"):
            self.review()

    def test_review_records_affected_and_assessed_unaffected_current_intent(self):
        self.fixture()
        self.add_need()
        self.finish_tasks()
        with self.assertRaisesRegex(WishError, "direct verification"):
            record_review(self.project(), "C-001", "Fine", [])
        with self.assertRaisesRegex(WishError, "unknown need"):
            self.review(affected=["N-404"])
        record = self.review()
        self.assertEqual((record["affected"], record["unaffected"]), (["N-001"], ["N-002"]))
        record = self.review(affected=["N-002"])
        self.assertEqual((record["affected"], record["unaffected"]), (["N-001", "N-002"], []))
        self.assertEqual(validate_review(self.project(), "C-001")["verdict"], "pass")

    def test_stale_review_names_what_changed(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.reviewed()
        (self.root / "new.py").write_text("pass\n", encoding="utf-8")
        (self.root / "app.py").write_text("def export():\n    return [1]\n", encoding="utf-8")
        self.edit_document("needs/N-001.md", outcome="Reconcile without retyping or copying")
        with self.assertRaises(WishError) as raised:
            validate_review(self.project(), "C-001")
        for text in ("stale", "new.py added", "app.py modified", "N-001 modified"):
            self.assertIn(text, str(raised.exception))
        self.assertEqual(str(raised.exception).count("app.py modified"), 1)
        self.assertIn("app.py modified", summary(self.project(), ["C-001"]))

    def test_task_updates_require_evidence_and_prerequisites(self):
        self.fixture()
        self.write_tasks([self.task(), self.task("C-001/T-002", depends_on=["C-001/T-001"])])
        with self.assertRaisesRegex(WishError, "evidence"):
            set_task(self.project(), "C-001/T-001", "done")
        with self.assertRaisesRegex(WishError, "prerequisites"):
            set_task(self.project(), "C-001/T-002", "done", "Checked")
        with self.assertRaisesRegex(WishError, "Unknown task"):
            set_task(self.project(), "C-001/T-009", "in-progress")
        set_task(self.project(), "C-001/T-001", "in-progress")
        self.assertEqual(self.project()["changes"]["C-001"]["meta"]["status"], "in-progress")
        set_task(self.project(), "C-001/T-001", "done", "Representative export check passed")
        set_task(self.project(), "C-001/T-002", "done", "Follow-up verified")
        self.review()
        self.assertEqual(self.project()["changes"]["C-001"]["meta"]["status"], "review")
        set_task(self.project(), "C-001/T-002", "open")
        self.assertEqual(self.project()["changes"]["C-001"]["meta"]["status"], "in-progress")
        with self.assertRaisesRegex(WishError, "not passing"):
            close_changes(self.project(), ["C-001"], "human")

    def test_repository_add_edit_and_delete_each_invalidate_review(self):
        self.reviewed()
        path = self.root / "new.py"
        path.write_text("pass\n", encoding="utf-8")
        with self.assertRaisesRegex(WishError, "stale"):
            close_changes(self.project(), ["C-001"], "human")
        self.review()
        path.write_text("raise RuntimeError()\n", encoding="utf-8")
        with self.assertRaisesRegex(WishError, "stale"):
            validate_review(self.project(), "C-001")
        self.review()
        path.unlink()
        with self.assertRaisesRegex(WishError, "stale"):
            validate_review(self.project(), "C-001")

    def test_executable_permission_changes_invalidate_review(self):
        self.reviewed()
        path = self.root / "app.py"
        for mode in (0o644, 0o655):
            with self.subTest(mode=oct(mode)):
                path.chmod(0o755)
                self.review()
                path.chmod(mode)
                with self.assertRaisesRegex(WishError, "stale"):
                    close_changes(self.project(), ["C-001"], "human")

    def test_projections_share_one_snapshot_but_next_command_observes_edits(self):
        self.reviewed()
        self.add_change()
        self.review("C-002")
        for project_view in (lambda: status_data(self.project()),
                             lambda: summary(self.project(), ["N-001"])):
            with patch("openwish.views.repository_snapshot", wraps=repository_snapshot) as views, \
                    patch("openwish.workflow.repository_snapshot", wraps=repository_snapshot) as workflow:
                project_view()
                self.assertEqual(views.call_count + workflow.call_count, 1)
        # Nor does a second review read the product files again.
        with patch("openwish.workflow.project_files", wraps=project_files) as listed:
            self.assertEqual({c["review"] for c in status_data(self.project())["changes"]}, {"fresh"})
            self.assertEqual(listed.call_count, 1)
        (self.root / "app.py").write_text("# changed after the first projection\n", encoding="utf-8")
        self.assertEqual({c["review"] for c in status_data(self.project())["changes"]}, {"stale"})

    def test_batch_closure_shares_snapshot_and_retention_distinguishes_unfinished_work(self):
        self.reviewed()
        self.add_change()
        self.review("C-002")
        with patch("openwish.workflow.repository_snapshot", wraps=repository_snapshot) as snapshot:
            close_changes(self.project(), ["C-001", "C-002"], "human")
            self.assertEqual(snapshot.call_count, 1)
        self.add_change("C-003")
        self.write_tasks([self.task("C-003/T-001", kind="manual")], "C-003")
        self.add_need()
        self.edit_document("needs/N-002.md", currency="retired")
        retention = status_data(self.project())["retention"]
        self.assertEqual(retention, {"cleanup_candidates": ["C-001", "C-002"],
                                     "awaiting_acceptance": [], "blocked_changes": ["C-003"],
                                     "retired_needs": ["N-002"]})

    def test_need_approach_evidence_and_policy_edits_each_invalidate_review(self):
        self.reviewed()
        for relative in ("needs/N-001.md", "changes/C-001/change.md", "policy.md"):
            with self.subTest(path=relative):
                path = self.root / "openwish" / relative
                path.write_text(path.read_text() + "\nA consequential clarification.\n", encoding="utf-8")
                with self.assertRaisesRegex(WishError, "stale"):
                    validate_review(self.project(), "C-001")
                self.review()
        self.write_tasks([self.task(status="done", evidence="Different checks were performed")])
        with self.assertRaisesRegex(WishError, "stale"):
            validate_review(self.project(), "C-001")

    def test_new_current_need_requires_review_but_unrelated_plan_edits_do_not(self):
        self.reviewed()
        self.add_change()
        self.assertEqual(validate_review(self.project(), "C-001")["verdict"], "pass")
        self.add_need()
        with self.assertRaisesRegex(WishError, "missing current"):
            validate_review(self.project(), "C-001")

    def test_blocked_review_cannot_close_and_latest_review_replaces_it(self):
        self.fixture()
        record_review(self.project(), "C-001", "Waiting for observation", ["Import check unavailable"],
                      verdict="blocked")
        with self.assertRaisesRegex(WishError, "not passing"):
            close_changes(self.project(), ["C-001"], "human")
        self.finish_tasks()
        self.review()
        self.assertEqual(read_json(self.root / "openwish/changes/C-001/review.json")["verdict"], "pass")
        self.assertEqual(len(list((self.root / "openwish/changes/C-001").glob("*review*"))), 1)

    def test_zero_task_verification_change_needs_no_invented_work(self):
        self.fixture()
        self.write_tasks([])
        self.review()
        close_changes(self.project(), ["C-001"], "human")

    def test_batch_closure_preflights_all_changes_before_writing(self):
        self.reviewed()
        self.add_change()
        with self.assertRaises(WishError):
            close_changes(self.project(), ["C-001", "C-002"], "human")
        self.assertEqual(self.project()["changes"]["C-001"]["meta"]["status"], "review")

    def test_readable_long_changes_can_be_reviewed_and_closed(self):
        self.reviewed()
        self.add_change()
        path = self.root / "openwish/changes/C-002/change.md"
        text = path.read_text()
        path.write_text(text + "Working detail.\n" * 600, encoding="utf-8")
        self.review("C-002")
        close_changes(self.project(), ["C-001", "C-002"], "human")
        for change in self.project()["changes"].values():
            self.assertEqual(change["meta"]["status"], "closed")

    def test_cleanup_disposes_work_and_leaves_intent_and_product_byte_identical(self):
        self.reviewed()
        close_changes(self.project(), ["C-001"], "human")
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*")
                  if p.is_file() and "changes" not in p.parts}
        clean_changes(self.project(), ["C-001"])
        self.assertFalse((self.root / "openwish/changes/C-001").exists())
        after = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*")
                 if p.is_file() and "changes" not in p.parts}
        self.assertEqual(before, after)
        self.assertEqual(self.project()["tasks"], [])
        self.assertEqual(status_data(self.project())["needs"][0]["changes"], [])
        self.assertIn("N-001", needs_context(self.project()))

    def test_cleanup_rejects_unclosed_changes_and_unknown_files_without_partial_deletion(self):
        self.reviewed()
        with self.assertRaisesRegex(WishError, "only closed"):
            clean_changes(self.project(), ["C-001"])
        close_changes(self.project(), ["C-001"], "human")
        self.add_change()
        self.review("C-002")
        close_changes(self.project(), ["C-002"], "human")
        path = self.root / "openwish/changes/C-002/important.md"
        path.write_text("Irreplaceable knowledge\n", encoding="utf-8")
        with self.assertRaisesRegex(WishError, "Unknown file preserved"):
            clean_changes(self.project(), ["C-001", "C-002"])
        self.assertTrue((self.root / "openwish/changes/C-001/change.md").exists())
        self.assertEqual(path.read_text(), "Irreplaceable knowledge\n")

    def test_cleanup_rejects_symlinks_without_touching_their_targets(self):
        self.reviewed()
        close_changes(self.project(), ["C-001"], "human")
        path = self.root / "openwish/changes/C-001/notes.md"
        path.symlink_to(self.root / "app.py")
        with self.assertRaisesRegex(WishError, "symlink"):
            clean_changes(self.project(), ["C-001"])
        self.assertTrue((self.root / "app.py").exists())
        self.assertTrue((path.parent / "change.md").exists())

    def test_closed_results_are_historical_and_can_be_cleaned_after_later_code_changes(self):
        self.reviewed()
        close_changes(self.project(), ["C-001"], "human")
        (self.root / "app.py").write_text("# later implementation\n", encoding="utf-8")
        self.assertEqual(status_data(self.project())["changes"][0]["review"], "historical")
        self.assertIn("Historical check", summary(self.project(), ["C-001"]))
        with self.assertRaisesRegex(WishError, "closed"):
            self.review()
        clean_changes(self.project(), ["C-001"])

    def test_compact_source_inputs_without_git(self):
        self.reviewed()
        record = read_json(self.root / "openwish/changes/C-001/review.json")
        source = record["inputs"]["source"]
        self.assertEqual(set(source), {"digest", "components"})
        self.assertLess(len(str(source)), 160)

    def test_openwish_edits_do_not_stale_reviews(self):
        self.reviewed()
        (self.root / "openwish/scratch.md").write_text("Working notes\n", encoding="utf-8")
        self.assertEqual(validate_review(self.project(), "C-001")["verdict"], "pass")

    def test_schema_5_reviews_stay_fresh_until_the_product_changes(self):
        self.reviewed()
        path = self.root / "openwish/changes/C-001/review.json"
        record = read_json(path)
        # The per-file map schema-5 reviews recorded, rebuilt the same way.
        files = {}
        for product_file in project_files(self.root):
            relative = product_file.relative_to(self.root).as_posix()
            if relative.startswith("openwish/"):
                continue
            content = hashlib.sha256(product_file.read_bytes()).hexdigest()[:16]
            executable = product_file.stat().st_mode & 0o111
            files[relative] = content + (f"+{executable:o}" if executable else "")
        record["inputs"]["source"] = {"files": files,
                                      "components": record["inputs"]["source"]["components"]}
        write_json(path, record)
        self.assertEqual(validate_review(self.project(), "C-001")["verdict"], "pass")
        (self.root / "app.py").write_text("def export():\n    return [1]\n", encoding="utf-8")
        with self.assertRaisesRegex(WishError, "product files changed"):
            validate_review(self.project(), "C-001")

    def test_malformed_review_is_actionable_and_prevents_closure(self):
        self.reviewed()
        path = self.root / "openwish/changes/C-001/review.json"
        review = read_json(path)
        for field, value in (("checks", []), ("affected", None), ("at", "not-a-date")):
            with self.subTest(field=field):
                write_json(path, {**review, field: value})
                with self.assertRaises(WishError):
                    close_changes(self.project(), ["C-001"], "human")


class TreeBackedReviewTests(ProjectCase):
    """In a git repository the recorded tree names each kind of product change."""

    def setUp(self):
        super().setUp()
        self.fixture()
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.finish_tasks()

    def stale(self, pattern):
        with self.assertRaisesRegex(WishError, pattern):
            validate_review(self.project(), "C-001")

    def test_compact_source_inputs_record_the_product_tree(self):
        record = self.review()
        source = record["inputs"]["source"]
        self.assertEqual(set(source), {"tree", "digest", "components"})
        self.assertLess(len(str(source)), 200)

    def test_recording_leaves_the_repository_index_untouched(self):
        self.review()
        staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=self.root,
                                capture_output=True, text=True, check=True).stdout
        self.assertEqual(staged.strip(), "")

    def test_each_kind_of_product_change_is_stale_and_named(self):
        (self.root / "lib.py").write_text("x = 0\n", encoding="utf-8")
        self.review()
        (self.root / "app.py").write_text("def export():\n    return [1]\n", encoding="utf-8")
        self.stale("app.py modified")
        self.review()
        (self.root / "new.py").write_text("pass\n", encoding="utf-8")
        self.stale("new.py added")
        self.review()
        (self.root / "lib.py").unlink()
        self.stale("lib.py removed")
        self.review()
        (self.root / "app.py").chmod(0o755)
        self.stale("app.py modified")
