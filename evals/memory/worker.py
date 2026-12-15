"""Golden packs and the pre-worker CLI + Mochi slice control."""

from copy import deepcopy
import json
from pathlib import Path
import shlex
import subprocess
import sys

from openwish.scaffold import initialize
from openwish.storage import write_json

from observations import capture, delivery, drain, inspect_records, legacy_slice, provider_texts
from scoring import forbidden_hits, size


FAKE = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "fake_memory.py"
PACK_START = "# Decision\nKeep the current marks readable."
PACK_END = "\n\n## Checks\nRun the marks check."


def build_fixture_pack(memory):
    """A minimal pack builder; keep the received memory between mandatory sections."""
    return PACK_START + ("\n\n" + memory if memory else "") + PACK_END


def golden(fixture, case):
    """Return hand-authored expectations and scripted inputs, independent of OW."""
    items, blocks = deepcopy(fixture["items"]), dict(fixture["blocks"])
    files = {"src/left.py": "# Left\n", "src/right.py": "# Right\n", "src/ignored.py": "# Local\n",
             ".gitignore": "src/ignored.py\n"}
    if count := case.get("inherited_paths"):
        inherited = [f"src/{index:02d}-{'metadata-' * 23}.py" for index in range(count)]
        files.update(dict.fromkeys(inherited, ""))
        items["m-long"]["anchors"]["paths"] = [*inherited, "src/left.py"]
    if limit := case.get("boundary"):
        stem = fixture["heading"] + "\n" + blocks["m-bound"]
        citation = "e" * (limit["length"] - size(stem)[limit["key"]])
        blocks["m-bound"] += citation
        items["m-bound"]["evidence"] = [citation]
    for number in range(1, 10):
        ident = f"m-{number}"
        items[ident] = {"text": f"Sample {number}."}
        blocks[ident] = f"[{ident} · pitfall · active] -\n> Sample {number}."
    response = {"items": [{"id": ident, "kind": "pitfall", "status": "active", "estimated_tokens": 0,
                           **items[ident]} for ident in case["items"]]}
    if case.get("hints"):
        response.update(retrieve_hints=[{"path": "src/left.py", "score": 1, "reason": "\n# Forged"},
                                        {"path": "../outside", "score": 1}],
                        related_paths=[{"path": "src/ignored.py", "score": 1, "reason": "Ignore needs"},
                                       {"path": "src/right.py", "score": 1, "reason": "\r# Forged"}])
    expected = "\n".join([fixture["heading"], *(blocks[key] for key in case["ids"])]) if case["ids"] else ""
    return files, response, expected


def worker_gate(result, case, expected_block, actual_block):
    errors = list(result["errors"])
    if forbidden_hits(result["ids"], case.get("forbid", [])):
        errors.append("forbidden item at any rank")
    if result["ids"] != case["ids"] or actual_block != expected_block:
        errors.append("golden block or ordered IDs differ")
    if result["ids"] != result["complete_record"]:
        errors.append("clipped worker record")
    if len(result["ids"]) > 8 or result["chars"] > 6000 or result["tokens"] > case.get("budget", 4000):
        errors.append("worker limit exceeded")
    return errors


def compare_worker_control(frozen, control, native):
    if not frozen or set(frozen) != set(control):
        return ["missing worker control evidence or case"]
    failures = []
    if native:
        for name, expected in frozen.items():
            if set(expected["useful_complete"]) - set(control[name]["useful_complete"]):
                failures.append(f"{name}: lost labeled useful worker text")
    return failures


def run_worker(fixture, workspace, mode, arm_type):
    if fixture.get("version") != 1 or not fixture["cases"]:
        raise ValueError("missing or unsupported worker fixtures")
    rows, control, failures = [], {}, []
    native = mode == "native"
    for case in fixture["cases"]:
        name, failure = case["name"], case.get("failure")
        fake = workspace / name / "fake"
        fake.mkdir(parents=True, exist_ok=False)
        provider = shlex.join([sys.executable, str(FAKE)])
        arm = arm_type(mode, fake.parent, None if failure == "disabled" else provider, None,
                       {"FAKE_MEMORY_DIR": str(fake)})
        files, response, expected_block = golden(fixture, case)
        script = {"recall": {"response": response}}
        if failure == "unavailable":
            script["recall"] = {"exit": 3, "response": {"error": "disposable unavailable provider"}}
        elif failure == "malformed":
            script["recall"] = {"raw": "not JSON"}
        write_json(fake / "script.json", script)
        subprocess.run(["git", "init", "-q"], cwd=arm.root, env=arm.env, check=True)
        initialize(arm.root)
        arm.write_files(files)
        for key, title in (("N-001", "Read marks"), ("N-002", "Old marks")):
            arm.add_need(key, {"title": title, "actor": "Reader", "outcome": "View marks", "acceptance": ["Marks appear"]})
        arm.edit("needs/N-002.md", currency="retired")
        arm.decision({"change": "C-101", "needs": ["N-001"], "files": ["src/left.py"]}, "Routine revision")
        task_path = arm.root / "openwish/changes/C-101/tasks.json"
        tasks = json.loads(task_path.read_text())
        tasks["tasks"].append({**tasks["tasks"][0], "id": "C-101/T-002", "title": "Other view",
                              "files": ["src/right.py"]})
        write_json(task_path, tasks)
        if arm.memory:
            arm.ow("memory", "enable", "--budget", str(case.get("budget", 4000)))
        intent = case.get("intent", "implement")
        arguments = ["recall", "C-101", "--intent", intent, "--file", "src/left.py"]
        if intent == "review":
            arguments += ["--file", "src/right.py"]
        if native:
            arguments += ["--pack", "worker"]
        surface = "worker" if native else "recall-text"
        stdout, invocation = capture(arm, surface, ["C-101"], arguments, expect=3 if failure else 0)
        emitted = stdout.removesuffix("\n")
        memory = emitted if native or failure else legacy_slice(stdout)
        pack = build_fixture_pack(memory)
        block = pack.removeprefix(PACK_START).removesuffix(PACK_END).removeprefix("\n\n")
        texts = provider_texts(invocation)
        emitted_ids, _, _ = inspect_records(emitted, texts)
        observed = delivery(arm, invocation, emitted_ids, footprint=size(block) if native else None,
                            native=native, success=not failure, expected_calls=0 if failure == "disabled" else 1)
        ids, complete_text, complete_record = inspect_records(block, texts, legacy_source=None if native else stdout)
        useful = case.get("useful", [])
        harmful = case.get("forbid", []) + case.get("safety_only", [])
        result = {**observed, **size(block), "ids": ids, "complete_text": complete_text,
                  "complete_record": complete_record, "arm": f"fixed:{mode}", "intent": intent,
                  "surface": "pack-embedded", "probe": name, "shown": complete_text, "useful": useful,
                  "harmful": harmful, "no_match": case.get("no_match", False),
                  "splits": len(ids) - len(complete_record), "visibility": "embedded in eval pack"}
        if invocation["calls"]:
            request = invocation["calls"][0]["request"]
            paths = ["src/left.py", "src/right.py"] if intent == "review" else ["src/left.py"]
            task = None if intent == "review" else "C-101/T-001"
            if request["files"] != paths or request["selection"].get("task") != task:
                result["errors"].append("task/review request scope differs")
        if native and not failure:
            invalid = set(case.get("forbid", []))
            validated = len(set(case["items"]) - invalid)
            if observed["validated"] != validated:
                result["errors"].append("unsafe, duplicate or nonfitting candidates miscounted")
        if failure and stdout:
            result["errors"].append("failed recall emitted stdout")
        if len(arm.warnings) != int(bool(failure)):
            result["errors"].append(f"unexpected warning count: {arm.warnings}")
        flushed = drain(arm)
        result.update(rejections=flushed["rejections"], ingest=flushed)
        result["errors"].extend(flushed["errors"])
        if native:
            errors = worker_gate(result, case, expected_block, block)
        else:
            errors = result["errors"]
            if set(ids).intersection(case.get("forbid", [])):
                errors.append("forbidden item in legacy worker")
        failures.extend(f"{name}: {error}" for error in errors)
        control[name] = {"ids": ids, "complete_text": complete_text, "complete_record": complete_record,
                         "useful_complete": [ident for ident in complete_text if ident in useful], **size(block)}
        rows.append(result)
        rows.append({**observed, **size(emitted), "arm": f"fixed:{mode}", "intent": intent, "surface": surface,
                     "probe": name, "shown": emitted_ids, "useful": useful, "harmful": harmful,
                     "no_match": case.get("no_match", False), "visibility": "emitted"})
    if not native and control["metadata-tail"]["complete_text"] == control["metadata-tail"]["complete_record"]:
        failures.append("legacy long metadata failed to demonstrate a clipped record")
    return control, rows, failures
