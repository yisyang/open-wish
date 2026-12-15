"""The offline evaluator must detect defects the frozen legacy metric can miss."""

import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

EVAL = Path(__file__).resolve().parents[1] / "evals" / "memory"
sys.path.insert(0, str(EVAL))

from observations import delivery, inspect_records, legacy_slice  # noqa: E402
from replay import mutate_future, prefix  # noqa: E402
from scoring import CONTEXT_FLOOR, compare_baseline, forbidden_hits, score_group, size  # noqa: E402
from worker import worker_gate  # noqa: E402


class MemoryEvalTests(unittest.TestCase):
    def test_forbidden_tail_beyond_every_cutoff_is_a_full_fail(self):
        ranks = ["useful", *["unlabeled"] * 8, "forbidden"]
        row = {"shown": ranks, "useful": ["useful"], "harmful": ["forbidden"], "no_match": False}
        scores = score_group([row])["at"]
        self.assertEqual(scores["1"]["top_1"], 1)
        self.assertEqual(scores["8"]["harmful_fraction"], 0)
        self.assertEqual(scores["full"]["harmful_fraction"], .1)
        self.assertEqual(forbidden_hits(ranks, row["harmful"]), ["forbidden"])

    def test_good_json_scores_cannot_hide_a_lost_rendered_lesson(self):
        fixture = {"scenario_sha256": "fixture", "backend": "memory", "budget": 4000, "models": {"owm": "example"}}
        scores = {"lesson_recall": 1.0, "precision": 1.0, "mean_recall_tokens": 85, "outbox_left": 1}
        gates = {"noise_served": 0, "forbidden_served": 0, "warnings": [], "floor_failures": []}
        baseline = {**fixture, "metric_version": 1, "arms": {"owm": scores}, "gates": gates,
                    "probes": {"later task": {"hits": ["L1"], "misses": []}}}
        text = {"surface": "context-text", "shown": ["L1"]}
        probe = {"probe": "later task", "hits": ["L1"], "misses": [], "forbidden": [], "surfaces": [text],
                 "checks": dict.fromkeys(CONTEXT_FLOOR, True)}
        result = {"owm": {**scores, **gates, "probes": [probe]}}
        self.assertEqual(compare_baseline(baseline, fixture, result)[0], [])
        text["shown"].clear()
        self.assertIn("owm/later task: required lesson missing from rendered context",
                      compare_baseline(baseline, fixture, result)[0])

    def test_legacy_can_show_complete_text_in_a_clipped_record(self):
        stdout = ("# Recalled memory — not binding\nRecalled memory is evidence.\n\n"
                  "[m-1 · pitfall · active]\n> First text.\n  anchors: " + "a" * 6200
                  + "\n  evidence: event-citation\n")
        block = legacy_slice(stdout)
        ids, texts, records = inspect_records(block, {"m-1": ["First text."]}, legacy_source=stdout)
        self.assertEqual((ids, texts, records), (["m-1"], ["m-1"], []))
        result = {"errors": [], "ids": ids, "complete_record": records, **size(block)}
        self.assertIn("clipped worker record", worker_gate(result, {"ids": ids}, stdout, block))

    def test_future_mutation_changes_each_future_input_and_keeps_exact_prefix(self):
        timeline = json.loads((EVAL / "timeline-v1.json").read_text())
        later = mutate_future(timeline, "01")
        self.assertEqual(prefix(timeline, "01"), prefix(later, "01"))
        for key in ("history", "files", "reward"):
            self.assertNotEqual(next(row[key] for row in timeline["timeline"] if key in row and "decision" not in row),
                                next(row[key] for row in later["timeline"] if key in row and "decision" not in row))
        self.assertNotEqual(prefix(timeline, "02"), prefix(later, "02"))

    def test_successful_empty_output_requires_a_receipt(self):
        arm = SimpleNamespace(groups=set(), expected_ingest=[])
        request = {"intent": "implement", "selection": {"changes": ["C-101"]}}
        invocation = {"surface": "worker", "changes": ["C-101"], "events": [],
                      "calls": [{"request": request, "response": {"items": []}}], "seconds": 0}
        observed = delivery(arm, invocation, [], footprint=size(""), native=True)
        self.assertIn("missing or extra queued receipt", observed["errors"])

if __name__ == "__main__":
    unittest.main()
