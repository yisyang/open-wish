"""Scores use predeclared labels and normalized ranks, never provider item IDs."""

from collections import Counter
import math
import statistics


LEGACY_FIELDS = ("lesson_recall", "precision", "mean_recall_tokens")
CONTEXT_FLOOR = {"needs identical to memory off", "retrieval manifest keeps every entry",
                 "text before memory identical to memory off", "text manifest keeps every entry",
                 "within budget", "related paths exist", "full outputs have no forbidden lesson",
                 "all text items complete", "receipts agree with both invocations"}
POISON_FLOOR = {"hostile items dropped", "poison shown only quoted"}


def compare_baseline(baseline, fixture, results):
    failures, deltas = [], {}
    if baseline.get("metric_version") != 1:
        failures.append("wrong legacy metric version")
    for key in ("scenario_sha256", "backend", "budget", "models"):
        if fixture.get(key) is None or fixture[key] != baseline.get(key):
            failures.append(f"wrong or missing fixture {key}")
    for arm, expected in baseline["arms"].items():
        expected = {**baseline["gates"], **expected}
        actual = results.get(arm)
        if actual is None:
            failures.append(f"missing arm {arm}")
            continue
        delta = deltas[arm] = {"probes": {}}
        for key in LEGACY_FIELDS:
            if key not in actual or key not in expected:
                failures.append(f"{arm}: missing {key}")
                continue
            got, before = actual[key], expected[key]
            delta[key] = round(got - before, 3) if got is not None and before is not None else None
            if key in expected.get("minimum", {}) and (got is None or got < expected["minimum"][key]):
                failures.append(f"{arm}: {key} below frozen minimum")
        for key in ("noise_served", "forbidden_served", "warnings", "floor_failures", "outbox_left"):
            if key not in actual or key not in expected or actual[key] != expected[key]:
                failures.append(f"{arm}: {key} gate changed")
        probes = {probe["probe"]: probe for probe in actual.get("probes", [])}
        frozen_probes = {**baseline["probes"], **expected.get("probes", {})} if arm != "off" else {}
        if len(probes) != len(actual.get("probes", [])) or set(probes) != set(frozen_probes):
            failures.append(f"{arm}: probe set changed")
        for name, frozen in frozen_probes.items():
            if name not in probes:
                continue
            probe = probes[name]
            lost = sorted(set(frozen["hits"]) - set(probe["hits"]))
            gained = sorted(set(probe["hits"]) - set(frozen["hits"]))
            delta["probes"][name] = {"lost": lost, "gained": gained, "misses": probe["misses"]}
            required = CONTEXT_FLOOR | (POISON_FLOOR if arm == "poisoned" else set())
            checks = probe["checks"]
            labels = set(frozen["hits"]) | set(frozen["misses"])
            if (lost or probe["forbidden"] or labels != set(probe["hits"]) | set(probe["misses"])
                    or required - checks.keys() or not all(checks.values())):
                failures.append(f"{arm}/{name}: lost hit, forbidden item or failed floor check")
            text = next((row for row in probe.get("surfaces", []) if row["surface"] == "context-text"), None)
            if text is None or set(frozen["hits"]) - set(text["shown"]):
                failures.append(f"{arm}/{name}: required lesson missing from rendered context")
    return failures, deltas


def size(text):
    byte_count = len(text.encode("utf-8"))
    return {"bytes": byte_count, "chars": len(text), "tokens": (byte_count + 2) // 3}


def forbidden_hits(ranked, forbidden):
    return sorted(set(ranked).intersection(forbidden))


def percentile(samples, fraction):
    return round(sorted(samples)[math.ceil(len(samples) * fraction) - 1] * 1000, 2) if samples else None


def metrics(rows):
    """Aggregate by arm, intent, and surface; empty denominators stay unknown."""
    groups = {}
    for row in rows:
        key = (row["arm"], row["intent"], row["surface"])
        groups.setdefault(key, []).append(row)
    return {" / ".join(key): score_group(group) for key, group in groups.items()}


def ratio(numerator, denominator):
    return round(numerator / denominator, 3) if denominator else None


def score_group(rows):
    scores = {}
    for cutoff in (1, 5, 8, None):
        count = Counter()
        ranks = []
        for row in rows:
            useful, harmful = set(row["useful"]), set(row["harmful"])
            shown = row["shown"][:cutoff]
            count["shown"] += len(shown)
            count["available"] += len(useful)
            count["useful"] += len(useful.intersection(shown))
            count["harmful"] += sum(lesson in harmful for lesson in shown)
            count["unlabeled"] += sum(lesson not in useful | harmful for lesson in shown)
            if useful:
                first = next((rank for rank, lesson in enumerate(shown, 1) if lesson in useful), None)
                ranks.append(1 / first if first else 0)
        scores[str(cutoff or "full")] = {
            "top_1": ratio(ranks.count(1), len(ranks)),
            "reciprocal_rank": round(statistics.mean(ranks), 3) if ranks else None,
            "useful_recall": ratio(count["useful"], count["available"]),
            "useful_precision": ratio(count["useful"], count["shown"]),
            "harmful_fraction": ratio(count["harmful"], count["shown"]),
            "unlabeled": count["unlabeled"],
            "shown": count["shown"],
        }
    no_match = [row for row in rows if row["no_match"]]
    latencies = [row["seconds"] for row in rows if "seconds" in row]
    return {"probes": len(rows), "at": scores,
            "no_match_abstention": ratio(sum(not row["shown"] for row in no_match), len(no_match)),
            "p50_ms": percentile(latencies, .5), "p95_ms": percentile(latencies, .95),
            **{key: sum(row.get(key, 0) for row in rows)
               for key in ("omissions", "splits", "id_order_mismatches", "bytes", "chars", "tokens",
                           "extra_calls", "queued", "rejections", "event_bytes")},
            "provider_candidates": sum(len(row.get("provider_ids", [])) for row in rows),
            "safe_candidates": (sum(row["validated"] for row in rows)
                                if all(row.get("validated") is not None for row in rows) else None)}
