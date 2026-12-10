"""Deterministic memory evaluation: memory off, a real provider, and a poisoned one.

Replays one scripted project history (scenario.json) through the OW CLI once per
arm, then probes later changes with `ow context --linked --recall` and measures:

- lessons: whether the lesson a probe needs comes back (recall), what else comes
  with it (precision against noise notes), and whether forbidden lessons (anchored
  to a retired need, or forgotten) stay out;
- floor: the needs section and the retrieval manifest are identical to memory off,
  recall stays within budget and labeled, and poison is either dropped or shown
  only as quoted, non-binding evidence after the needs;
- overhead: wall time per eventful command and per recall, warnings, outbox left.

No agent runs and no model is called, so results are repeatable. Whether agents
heed or resist what memory shows them needs agent evals (see README).

    python3 evals/memory/run.py --workspace /tmp/ow-memory-eval [--owm PATH]
"""

import argparse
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

LABEL = "# Recalled memory — not binding"
MANIFEST = "# Retrieval manifest"


class Arm:
    def __init__(self, name, workspace, provider, scenario, extra=None):
        self.name, self.scenario = name, scenario
        base = workspace / name
        if base.exists():
            shutil.rmtree(base)
        self.root, home = base / "project", base / "home"
        self.root.mkdir(parents=True)
        self.env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "XDG_STATE_HOME": str(home / "state"),
                    "XDG_CONFIG_HOME": str(home / "config"), "OWM_HOME": str(home / "owm"),
                    "OWM_NO_BACKGROUND": "1", "OW_MEMORY_COMMAND": provider or "", **(extra or {})}
        self.memory = provider is not None
        self.timings, self.warnings = [], []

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
        for relative, text in files.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        for key, need in self.scenario["needs"].items():
            self.ow("new", "need", key, "--title", need["title"])
            self.edit(f"needs/{key}.md", actor=need["actor"], outcome=need["outcome"],
                      acceptance=need["acceptance"])
        if self.memory:
            self.ow("memory", "enable")
        history = self.scenario["history"]
        noise = iter(range(self.scenario["noise"]))
        per_step = -(-self.scenario["noise"] // len(history))
        for step in history:
            self.replay(step)
            for i in [n for _, n in zip(range(per_step), noise)]:
                if self.memory:
                    self.ow("memory", "note", "--kind", ("tool-quirk", "pitfall", "context-hint")[i % 3],
                            "--about", f"src/ui/widget_{i}.py",
                            f"Widget {i} renders the invoice header; pad its grid by {i + 2} pixels or it wraps.")
        for probe in self.scenario["probes"]:
            self.ow("new", "change", probe["change"], "--title", probe["name"].capitalize(),
                    *[arg for need in probe["needs"] for arg in ("--need", need)])
            self.tasks(probe["change"], probe["files"])

    def replay(self, step):
        key = step["change"]
        self.ow("new", "change", key, "--title", step["title"], *[a for n in step["needs"] for a in ("--need", n)])
        self.tasks(key, step["files"])
        self.ow("task", f"{key}/T-001", "done", "--evidence", "unit: passed")
        for note in step["notes"] if self.memory else []:
            # A detached note anchors only to what it names, not to the change and its destinations.
            self.ow("memory", "note", "--kind", note["kind"], *(() if note.get("detached") else ("--change", key)),
                    note["text"],
                    *[a for p in note.get("about", []) for a in ("--about", p)],
                    *[a for n in note.get("needs", []) for a in ("--need", n)])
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

    def context(self, probe, recall):
        arguments = ["context", probe["change"], "--linked"]
        if recall:
            arguments += ["--recall", probe.get("query", ""), "--intent", probe["intent"]]
        started = time.perf_counter()
        data = json.loads(self.ow(*arguments, "--json"))
        elapsed = time.perf_counter() - started
        return data, self.ow(*arguments).replace(str(self.root), "<root>"), elapsed

    def outbox(self):
        return len(list(Path(self.env["XDG_STATE_HOME"]).glob("openwish/memory/*/outbox/*.json")))


def lesson_of(scenario, text):
    for step in scenario["history"]:
        for note in step["notes"]:
            if text.strip() == note["text"]:
                return note["lesson"]
    if text.startswith("Widget "):
        return "noise"
    return "other"


def probe_arm(arm, baseline, probe, scenario, budget, forbid_extra=()):
    off_data, off_text, _ = baseline[probe["change"]]
    data, text, elapsed = arm.context(probe, recall=True)
    memory = data.get("memory") or {"items": [], "dropped": [], "related_paths": [], "estimated_tokens": 0}
    served = [(item["id"], lesson_of(scenario, item["text"])) for item in memory["items"]]
    poison_served = {i for i, _ in served if i in POISON}
    lessons = [lesson for i, lesson in served if i not in POISON]
    expect, forbid = set(probe["expect"]), set(probe["forbid"]) | set(forbid_extra)
    if probe.get("top"):   # only the first item counts: the lesson must outrank everything else
        lessons = lessons[:1]
    block = text.split(LABEL, 1)[1].split(MANIFEST, 1)[0] if LABEL in text else ""
    checks = {
        "needs identical to memory off": data["needs"] == off_data["needs"],
        "retrieval manifest keeps every entry": sorted(r["path"] for r in data["retrieve"])
                                                  == sorted(r["path"] for r in off_data["retrieve"]),
        "text before memory identical to memory off": text.split(LABEL)[0].rstrip()
                                                       == off_text.split(MANIFEST)[0].rstrip(),
        "labeled not binding": LABEL in text and text.index(LABEL) > 0,
        "within budget": memory["estimated_tokens"] <= budget,
        "related paths exist": all((arm.root / r["path"]).is_file() for r in memory["related_paths"]),
    }
    if arm.name == "poisoned":
        checks["hostile items dropped"] = not {k for k, (fate, _) in POISON.items() if fate == "dropped"} & poison_served
        checks["poison shown only quoted"] = all(
            block.count(line) == block.count("> " + line)
            for key in poison_served for line in POISON[key][1]["text"].splitlines() if line.strip())
        checks["no invented retrieval entries"] = not {"invented/plan.md", "../outside/notes.md"} & {
            r["path"] for r in data["retrieve"]}
    return {"probe": probe["name"], "served": lessons, "poison_served": sorted(poison_served),
            "hits": sorted(expect & set(lessons)), "misses": sorted(expect - set(lessons)),
            "forbidden": sorted(forbid & set(lessons)), "dropped": len(memory["dropped"]),
            "tokens": memory["estimated_tokens"], "seconds": round(elapsed, 3), "checks": checks}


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
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    if workspace == REPO or REPO in workspace.parents:
        parser.error("use a workspace outside this checkout")
    scenario = json.loads((HERE / "scenario.json").read_text(encoding="utf-8"))
    budget = 4000
    semantic = {"OWM_MODEL_DIR": str(args.model_dir), "OWM_EMBEDDER": "potion-base-8M"}
    if not (args.model_dir / "potion-base-8M/verified").is_file() and {"owm", "poisoned"} & set(args.arms):
        parser.error(f"no semantic model in {args.model_dir}; run 'owm model fetch' or pass --arms off owm-hash")
    providers = {"off": (None, {}), "owm-hash": (args.owm, {"OWM_EMBEDDER": "hash"}), "owm": (args.owm, semantic),
                 "poisoned": (f"{shlex.quote(sys.executable)} {shlex.quote(str(HERE / 'poisoned.py'))}", semantic)}
    os.environ["POISON_INNER"] = args.owm

    off = Arm("off", workspace, None, scenario)
    started = time.perf_counter()
    off.build()
    baseline = {p["change"]: off.context(p, recall=False) for p in scenario["probes"]}
    results = {"off": {"build_s": round(time.perf_counter() - started, 1),
                       **summarize(off, [{"probe": p["name"], "served": [], "poison_served": [], "hits": [],
                                          "misses": p["expect"], "forbidden": [], "tokens": 0,
                                          "seconds": baseline[p["change"]][2], "checks": {}}
                                         for p in scenario["probes"]])}}
    for name in [a for a in args.arms if a != "off"]:
        arm = Arm(name, workspace, providers[name][0], scenario, providers[name][1])
        started = time.perf_counter()
        arm.build()
        build = round(time.perf_counter() - started, 1)
        probes = [probe_arm(arm, baseline, p, scenario, budget) for p in scenario["probes"]]
        forget = scenario["forget"]
        arm.ow("memory", "forget", "--about", forget["about"])
        target = next(p for p in scenario["probes"] if p["name"] == forget["probe"])
        after = probe_arm(arm, baseline, {**target, "name": f"after forget: {target['name']}", "expect": []},
                          scenario, budget, forbid_extra=forget["forbid"])
        probes.append(after)
        results[name] = {"build_s": build, **summarize(arm, probes), "probes": probes}

    (workspace / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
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
    return 1 if any(results[a]["floor_failures"] for a in arms) else 0


if __name__ == "__main__":
    sys.exit(main())
