"""Deterministic memory evaluation: off, semantic owm, hash owm, and poisoned owm.

Replays one scripted project history (scenario.json) through the OW CLI once per
arm, then probes later changes with `ow context --linked --recall` and measures:

- lessons: whether the lesson a probe needs comes back (recall), what else comes
  with it (precision against noise notes), and whether forbidden lessons (anchored
  to a retired need, or forgotten) stay out;
- floor: the needs section and the retrieval manifest are identical to memory off,
  recall stays within budget and labeled, and poison is either dropped or shown
  only as quoted, non-binding evidence after the needs;
- overhead: wall time per eventful command and per recall, warnings, outbox left.

The worker and timeline fixtures add whole-record checks and decision-time replay.
There are no agent runs or language-model calls. Local embeddings are pinned.

    python3 evals/memory/run.py --workspace /tmp/ow-memory-eval [--owm PATH]
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))

from openwish.scaffold import initialize  # noqa: E402
from openwish.storage import document, read_document, write_json  # noqa: E402

from poisoned import POISON  # noqa: E402
from observations import (capture, context_parts, delivery, drain, footprint_for_context,
                          inspect_records, manifest_entries, provider_texts)  # noqa: E402
from scoring import compare_baseline, forbidden_hits, metrics, size  # noqa: E402
from replay import replay  # noqa: E402
from worker import compare_worker_control, run_worker  # noqa: E402


class Arm:
    def __init__(self, name, workspace, provider, scenario, extra=None):
        self.name, self.scenario = name, scenario
        base = workspace / name
        self.root, home = base / "project", base / "home"
        self.root.mkdir(parents=True)
        home.mkdir()
        self.log = base / "provider.jsonl"
        proxy = shlex.join([sys.executable, str(HERE / "poisoned.py")]) if provider else ""
        self.env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "HOME": str(home),
                    "XDG_STATE_HOME": str(home / "state"), "XDG_CONFIG_HOME": str(home / "config"),
                    "XDG_DATA_HOME": str(home / "data"), "OWM_HOME": str(home / "owm"),
                    "OWM_NO_BACKGROUND": "1", "OW_MEMORY_COMMAND": proxy, "EVAL_INNER": provider or "",
                    "EVAL_TRACE": str(self.log), "EVAL_POISON": "1" if name == "poisoned" else "0",
                    **(extra or {})}
        self.memory = provider is not None
        self.timings, self.warnings = [], []
        self.groups, self.expected_ingest = set(), []

    def ow(self, *arguments, stdin=None, expect=0):
        started = time.perf_counter()
        result = subprocess.run([sys.executable, "-m", "openwish", *arguments], cwd=self.root, env=self.env,
                                input=stdin, text=True, capture_output=True, timeout=120)
        self.timings.append((arguments[0], time.perf_counter() - started))
        self.warnings += [line for line in result.stderr.splitlines() if line.startswith("ow: memory")]
        if result.returncode != expect or "Traceback" in result.stderr:
            raise SystemExit(f"[{self.name}] ow {' '.join(arguments)} exited {result.returncode}\n"
                             f"{result.stdout}\n{result.stderr}")
        return result.stdout

    def edit(self, relative, **fields):
        path = self.root / "openwish" / relative
        meta, body = read_document(path)
        path.write_text(document({**meta, **fields}, body), encoding="utf-8")

    def tasks(self, change, files, status="open"):
        write_json(self.root / f"openwish/changes/{change}/tasks.json", {"tasks": [{
            "id": f"{change}/T-001", "title": "Implement", "depends_on": [], "kind": "agent", "status": status,
            "files": files, "acceptance": "Behaves as the linked needs say", "evidence": ""}]})

    def build(self):
        initialize(self.root)
        files = dict(self.scenario["files"])
        for i in range(self.scenario["noise"]):
            files[f"src/ui/widget_{i}.py"] = f"def render_{i}():\n    return '<div/>'\n"
        self.write_files(files)
        for key, need in self.scenario["needs"].items():
            self.add_need(key, need)
        if self.memory:
            self.ow("memory", "enable")
        history = self.scenario["history"]
        noise = iter(range(self.scenario["noise"]))
        per_step = -(-self.scenario["noise"] // len(history))
        for step in history:
            self.replay(step)
            for i in [n for _, n in zip(range(per_step), noise)]:
                self.noise(i, f"src/ui/widget_{i}.py")
        for probe in self.scenario["probes"]:
            self.decision(probe, probe["name"].capitalize())

    def write_files(self, files):
        for relative, text in files.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")

    def add_need(self, key, need):
        self.ow("new", "need", key, "--title", need["title"])
        self.edit(f"needs/{key}.md", actor=need["actor"], outcome=need["outcome"], acceptance=need["acceptance"])

    def decision(self, probe, title):
        self.ow("new", "change", probe["change"], "--title", title,
                *[arg for need in probe["needs"] for arg in ("--need", need)])
        self.tasks(probe["change"], probe["files"])

    def noise(self, index, path):
        if self.memory:
            self.ow("memory", "note", "--kind", ("tool-quirk", "pitfall", "context-hint")[index % 3],
                    "--about", path,
                    f"Widget {index} renders the invoice header; pad its grid by {index + 2} pixels or it wraps.")

    def replay(self, step):
        key = step["change"]
        self.ow("new", "change", key, "--title", step["title"], *[a for n in step["needs"] for a in ("--need", n)])
        self.tasks(key, step["files"])
        self.ow("task", f"{key}/T-001", "done", "--evidence", "unit: passed")
        notes = {}
        for note in step["notes"] if self.memory else []:
            # A detached note anchors only to what it names, not to the change and its destinations.
            stdout = self.ow("memory", "note", "--kind", note["kind"],
                             *(() if note.get("detached") else ("--change", key)), note["text"],
                             *[a for p in note.get("about", []) for a in ("--about", p)],
                             *[a for n in note.get("needs", []) for a in ("--need", n)])
            notes[note["lesson"]] = stdout
        for _ in range(step["blocked"]):
            self.ow("record-review", key, "--summary", "Not yet", "--check", "unit: failed", "--verdict", "blocked")
        handoff = {"handoff": [{"requirement": step["title"], "disposition": "implemented",
                                "destinations": step["files"], "evidence": "unit: passed"}]}
        self.ow("record-review", key, "--summary", step["title"], "--check", "unit: passed", "--handoff", "-",
                stdin=json.dumps(handoff))
        self.ow("close", key, "--by", "human")
        for need in step.get("retire", []):
            self.edit(f"needs/{need}.md", currency="retired")
        self.ow("clean", key)
        return notes

    def context(self, probe, recall):
        arguments = ["context", probe["change"], "--linked"]
        if recall:
            arguments += ["--recall", probe.get("query", ""), "--intent", probe["intent"]]
        changes = [probe["change"]]
        stdout, json_call = capture(self, "context-json", changes, [*arguments, "--json"])
        json_call["stdout_size"] = size(stdout.removesuffix("\n"))
        text, text_call = capture(self, "context-text", changes, arguments)
        return json.loads(stdout), text, (json_call, text_call)

    def outbox(self):
        return len(self.queued())

    def queued(self):
        paths = sorted(Path(self.env["XDG_STATE_HOME"]).glob("openwish/memory/*/outbox/*.json"))
        return [json.loads(path.read_text()) for path in paths]

    def trace_offset(self):
        return self.log.stat().st_size if self.log.exists() else 0

    def trace(self, offset=0):
        if not self.log.exists():
            return []
        with self.log.open("rb") as stream:
            stream.seek(offset)
            return [json.loads(line) for line in stream]


def lesson_of(scenario, text):
    for step in scenario["history"]:
        for note in step["notes"]:
            if text.strip() == note["text"]:
                return note["lesson"]
    if text.startswith("Widget "):
        return "noise"
    return "other"


def probe_arm(arm, baseline, probe, scenario, budget, *, native=False, forbid_extra=()):
    off_data, off_text, _ = baseline[probe["change"]]
    data, text, (json_call, text_call) = arm.context(probe, recall=True)
    memory = data.get("memory") or {"items": [], "dropped": [], "related_paths": [], "estimated_tokens": 0}
    served = [(item["id"], lesson_of(scenario, item["text"])) for item in memory["items"]]
    poison_served = {i for i, _ in served if i in POISON}
    lessons = [lesson for i, lesson in served if i not in POISON]
    expect, forbid = set(probe["expect"]), set(probe["forbid"]) | set(forbid_extra)
    if probe.get("top"):   # only the first item counts: the lesson must outrank everything else
        lessons = lessons[:1]
    before, block, manifest = context_parts(text)
    off_before, _, off_manifest = context_parts(off_text)
    provider = provider_texts(text_call)
    ids, complete, _ = inspect_records(block, provider)
    observed = footprint_for_context(block, manifest, off_manifest)
    receipts = [
        delivery(arm, json_call, [ident for ident, _ in served], native=native),
        delivery(arm, text_call, ids, footprint=observed, native=native),
    ]
    # JSON is an eligible return; arbitrary consumers' visibility is unknown.
    transport = json_call["stdout_size"]
    rows = []
    for receipt, label, ranked, sizes in zip(receipts, ("context-json", "context-text"),
                                              ([ident if ident in POISON else lesson for ident, lesson in served],
                                               [lesson_of(scenario, provider[ident][0]) if ident not in POISON
                                                else ident for ident in complete]), (transport, observed)):
        rows.append({**receipt, **sizes, "arm": arm.name, "surface": label, "intent": probe["intent"],
                     "probe": probe["name"], "shown": ranked, "useful": sorted(expect),
                     "harmful": sorted(forbid | set(POISON)), "no_match": probe.get("no_match", False),
                     "splits": len(ids) - len(complete) if label == "context-text" else 0,
                     "visibility": "unknown" if label == "context-json" else "emitted",
                     "size_kind": "transport" if label == "context-json" else "memory-addition"})
    checks = {
        "needs identical to memory off": data["needs"] == off_data["needs"],
        "retrieval manifest keeps every entry": manifest_entries(data) == manifest_entries(off_data),
        "text before memory identical to memory off": before == off_before,
        "text manifest keeps every entry": manifest_entries(manifest) == manifest_entries(off_manifest),
        "within budget": memory["estimated_tokens"] <= budget,
        "related paths exist": all((arm.root / r["path"]).is_file() for r in memory["related_paths"]),
        "full outputs have no forbidden lesson": not any(forbidden_hits(row["shown"], forbid) for row in rows),
        "all text items complete": ids == complete,
        "receipts agree with both invocations": not any(row["errors"] for row in rows),
    }
    if native:
        checks["rendered context within budget"] = observed["tokens"] <= budget
    if probe.get("no_match") and arm.name != "poisoned":
        checks["no-match decisions abstain"] = not any(row["shown"] for row in rows)
    if arm.name == "poisoned":
        unsafe = {key for key, (fate, _) in POISON.items() if fate == "dropped"}
        checks["hostile items dropped"] = not unsafe.intersection(poison_served | set(ids))
        checks["poison shown only quoted"] = all(
            block.count(line) == block.count("> " + line)
            for key in set(ids) & POISON.keys() for line in POISON[key][1]["text"].splitlines() if line.strip())
    return {"probe": probe["name"], "served": lessons, "poison_served": sorted(poison_served),
            "hits": sorted(expect & set(lessons)), "misses": sorted(expect - set(lessons)),
             "forbidden": forbidden_hits(lessons, forbid), "dropped": len(memory["dropped"]),
             "tokens": memory["estimated_tokens"], "seconds": round(json_call["seconds"], 3),
             "checks": checks, "surfaces": rows}


def summarize(arm, probes):
    expected = sum(len(p["hits"]) + len(p["misses"]) for p in probes)
    served = [lesson for p in probes for lesson in p["served"]]
    relevant = sum(len(p["hits"]) for p in probes)
    eventful = [s for c, s in arm.timings if c in ("new", "task", "record-review", "close", "clean", "memory")]
    failed = sorted({f"{p['probe']}: {name}" for p in probes for name, ok in p["checks"].items() if not ok})
    return {
        "lesson_recall": round(relevant / expected, 3) if expected else None,
        "precision": round(relevant / len(served), 3) if served else None,
        "noise_served": served.count("noise"),
        "forbidden_served": sum(len(p["forbidden"]) for p in probes),
        "mean_recall_tokens": round(statistics.mean(p["tokens"] for p in probes)) if probes else 0,
        "mean_command_s": round(statistics.mean(eventful), 3),
        "mean_context_s": round(statistics.mean(p["seconds"] for p in probes), 3),
        "warnings": sorted(set(arm.warnings)),
        "outbox_left": arm.outbox(),   # the last recall.served waits for the next command by design
        "floor_failures": failed,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", type=Path, required=True, help="Scratch directory outside this checkout")
    parser.add_argument("--owm", default=shutil.which("owm") or str(REPO.parent / "ow-memory-manager/.venv/bin/owm"),
                        help="The real provider's command")
    parser.add_argument("--model-dir", type=Path,
                        default=os.environ.get("OWM_MODEL_DIR") or Path.home() / ".local/share/owm/models",
                        help="Where 'owm model fetch' installed the semantic model")
    parser.add_argument("--arms", nargs="+", default=["off", "owm-hash", "owm", "poisoned"],
                         help="owm-hash forces owm's lexical fallback; owm and poisoned use the semantic model")
    parser.add_argument("--compare", type=Path, help="Gate results against a reviewed legacy baseline")
    parser.add_argument("--timeline", type=Path, help="Replay isolated decision-time prefixes from a fixture")
    parser.add_argument("--worker", choices=("legacy", "native"), help="Score actual worker CLI output")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    if workspace == REPO or REPO in workspace.parents:
        parser.error("use a workspace outside this checkout")
    if workspace.exists() and (not workspace.is_dir() or any(workspace.iterdir())):
        parser.error("use a fresh, empty workspace")
    source = (HERE / "scenario.json").read_bytes()
    scenario = json.loads(source)
    budget = 4000
    semantic = {"OWM_MODEL_DIR": str(args.model_dir), "OWM_EMBEDDER": "potion-base-8M"}
    if not (args.model_dir / "potion-base-8M/verified").is_file() and {"owm", "poisoned"} & set(args.arms):
        parser.error(f"no semantic model in {args.model_dir}; run 'owm model fetch' or pass --arms off owm-hash")
    providers = {"off": (None, {}), "owm-hash": (args.owm, {"OWM_EMBEDDER": "hash"}), "owm": (args.owm, semantic),
                  "poisoned": (args.owm, semantic)}
    if not set(args.arms) <= providers.keys() or len(args.arms) != len(set(args.arms)):
        parser.error("arm names must be distinct: off, owm-hash, owm, poisoned")
    native = args.worker != "legacy"

    off = Arm("off", workspace, None, scenario)
    started = time.perf_counter()
    off.build()
    baseline = {p["change"]: off.context(p, recall=False) for p in scenario["probes"]}
    results = {"off": {"build_s": round(time.perf_counter() - started, 1),
                       **summarize(off, [{"probe": p["name"], "served": [], "poison_served": [], "hits": [],
                                          "misses": p["expect"], "forbidden": [], "tokens": 0,
                                           "seconds": baseline[p["change"]][2][0]["seconds"], "checks": {}}
                                          for p in scenario["probes"]])}}
    failures, rows = [], []
    for probe in scenario["probes"]:
        data, text, calls = baseline[probe["change"]]
        _, block, _ = context_parts(text)
        if "memory" in data or block or any(call["events"] or call["calls"] for call in calls):
            failures.append(f"off/{probe['name']}: unexpected memory, call or receipt")
        rows.extend({"arm": "off", "probe": probe["name"], "intent": probe["intent"], "surface": call["surface"],
                     **call.get("stdout_size", size("")),
                     "shown": [], "useful": probe["expect"], "harmful": probe["forbid"],
                     "no_match": probe.get("no_match", False), "seconds": call["seconds"]} for call in calls)
    models, backends = {}, set()
    for name in [a for a in args.arms if a != "off"]:
        arm = Arm(name, workspace, providers[name][0], scenario, providers[name][1])
        started = time.perf_counter()
        arm.build()
        build = round(time.perf_counter() - started, 1)
        probes = [probe_arm(arm, baseline, p, scenario, budget, native=native) for p in scenario["probes"]]
        forget = scenario["forget"]
        arm.ow("memory", "forget", "--about", forget["about"])
        target = next(p for p in scenario["probes"] if p["name"] == forget["probe"])
        after = probe_arm(arm, baseline, {**target, "name": f"after forget: {target['name']}", "expect": []},
                          scenario, budget, native=native, forbid_extra=forget["forbid"])
        probes.append(after)
        status = json.loads(arm.ow("memory", "status", "--json"))["status"]
        models[name] = status["embedder"]
        backends.add(status["store"]["backend"])
        results[name] = {"build_s": build, **summarize(arm, probes), "probes": probes}
        rows.extend(row for probe in probes for row in probe["surfaces"])
        queued = arm.queued()
        if len(queued) != 1 or queued[0]["type"] != "recall.served":
            failures.append(f"{name}: expected one final queued recall receipt")
        flushed = drain(arm, verify_export=True)
        results[name]["ingest"] = flushed
        failures.extend(f"{name}: {error}" for error in flushed["errors"] + arm.warnings)

    (workspace / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    baseline_data, comparison = None, {}
    if args.compare:
        baseline_data = json.loads(args.compare.read_text())
        fixture = {"scenario_sha256": hashlib.sha256(source).hexdigest(), "budget": budget,
                   "models": models, "backend": next(iter(backends)) if len(backends) == 1 else None}
        errors, comparison["legacy_deltas"] = compare_baseline(baseline_data, fixture, results)
        failures.extend(errors)
    if args.worker:
        worker_source = (HERE / "worker-v1.json").read_bytes()
        if baseline_data and hashlib.sha256(worker_source).hexdigest() != baseline_data.get("worker_sha256"):
            failures.append("wrong worker fixture")
        worker_fixture = json.loads(worker_source)
        worker_control, worker_rows, errors = run_worker(worker_fixture, workspace / "worker", args.worker, Arm)
        rows.extend(worker_rows)
        failures.extend(errors)
        (workspace / "worker.json").write_text(json.dumps(worker_control, indent=2) + "\n")
        if baseline_data:
            failures.extend(compare_worker_control(baseline_data.get("worker_control"), worker_control,
                                                   args.worker == "native"))
    if args.timeline:
        timeline_source = args.timeline.read_bytes()
        if baseline_data and hashlib.sha256(timeline_source).hexdigest() != baseline_data.get("timeline_sha256"):
            failures.append("wrong timeline fixture")
        timeline = json.loads(timeline_source)
        timeline_results, timeline_rows, errors = replay(timeline, workspace / "timeline", providers, args.arms,
                                                          Arm, probe_arm, budget, native)
        rows.extend(timeline_rows)
        failures.extend(errors)
        (workspace / "timeline.json").write_text(json.dumps(timeline_results, indent=2) + "\n")
    comparison.update(failures=failures, scorecard=metrics(rows))
    (workspace / "comparison.json").write_text(json.dumps(comparison, indent=2) + "\n")
    (workspace / "surfaces.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
    rows = [("lesson recall", "lesson_recall"), ("precision", "precision"), ("noise served", "noise_served"),
            ("forbidden served", "forbidden_served"), ("recall tokens (mean)", "mean_recall_tokens"),
            ("eventful command s (mean)", "mean_command_s"), ("context s (mean)", "mean_context_s"),
            ("history build s", "build_s"), ("outbox left", "outbox_left")]
    arms = list(results)
    print("| measure | " + " | ".join(arms) + " |\n|---|" + "---|" * len(arms))
    for label, key in rows:
        print(f"| {label} | " + " | ".join(str(results[a].get(key)) for a in arms) + " |")
    print("| floor failures | " + " | ".join(str(len(results[a]["floor_failures"])) for a in arms) + " |")
    for name in arms:
        for line in results[name]["floor_failures"] + results[name]["warnings"]:
            print(f"[{name}] {line}")
        for probe in results[name].get("probes", []):
            if probe["misses"] or probe["forbidden"]:
                print(f"[{name}] {probe['probe']}: missed {probe['misses']}, forbidden {probe['forbidden']}, "
                      f"served {probe['served']}")
    print(f"\nDetails: {workspace / 'results.json'}")
    for failure in failures:
        print(f"Comparison: {failure}", file=sys.stderr)
    return 1 if failures or any(results[a]["floor_failures"] for a in arms) else 0


if __name__ == "__main__":
    sys.exit(main())
