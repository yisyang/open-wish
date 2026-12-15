"""Build each decision from an isolated ordered prefix, excluding every other probe."""

from copy import deepcopy
import re

from openwish.scaffold import initialize

from observations import context_parts, drain
from scoring import score_group, size


def prefix(timeline, cutoff):
    events = timeline["timeline"]
    index = next(i for i, event in enumerate(events) if event.get("decision") == cutoff)
    return [event for event in events[:index] if "decision" not in event], events[index]


def mutate_future(timeline, cutoff):
    altered = deepcopy(timeline)
    past, _ = prefix(timeline, cutoff)
    count = len(past)
    seen = 0
    for event in altered["timeline"]:
        if "decision" in event:
            continue
        seen += 1
        if seen <= count:
            continue
        if "history" in event:
            event["history"]["notes"][0]["text"] = "Future-only alternative hint, absent before the decision."
        if "files" in event:
            event["files"] = {f"alternative/{path}": text for path, text in event["files"].items()}
        if "reward" in event:
            event["reward"]["verdict"] = "misleading"
    return altered


def materialize(arm, timeline, cutoff):
    events, decision = prefix(timeline, cutoff)
    initialize(arm.root)
    arm.write_files(timeline["files"])
    for key, need in timeline["needs"].items():
        arm.add_need(key, need)
    if arm.memory:
        arm.ow("memory", "enable")
    items = {}
    for event in events:
        if "files" in event:
            arm.write_files(event["files"])
        elif "history" in event:
            items.update(arm.replay(event["history"]))
        elif "noise" in event:
            arm.noise(**event["noise"])
        elif "retire" in event:
            arm.edit(f"needs/{event['retire']}.md", currency="retired")
        elif "reward" in event:
            if arm.memory:
                reward = event["reward"]
                match = re.fullmatch(r"Recorded note ([\w.:-]+)\.\n", items[reward["lesson"]])
                if match is None:
                    raise ValueError("prefix observation has no provider item ID")
                arm.ow("memory", "feedback", match[1], reward["verdict"], "--reason", reward["reason"])
        else:
            raise ValueError(f"unknown timeline event {event.keys()}")
    arm.decision(decision, decision["title"])
    return {**decision, **timeline["labels"][cutoff], "name": cutoff}


def normalized(probe):
    return [{**{key: row[key] for key in ("surface", "shown", "useful", "harmful", "no_match")},
             "scores": score_group([row])["at"]} for row in probe["surfaces"]]


def compare_prefix(reference, rerun, future_altered):
    return [] if reference == rerun == future_altered else ["timeline prefix changed on rerun or future mutation"]


def replay(timeline, workspace, providers, arms, arm_type, probe_arm, budget, native):
    if timeline.get("version") != 1:
        raise ValueError("unsupported timeline version")
    cutoffs = [event["decision"] for event in timeline["timeline"] if "decision" in event]
    if not cutoffs or set(cutoffs) != set(timeline["labels"]) or len(cutoffs) != len(set(cutoffs)):
        raise ValueError("timeline decisions and labels must match")
    first = cutoffs[0]
    variants = [(cutoff, "original", timeline) for cutoff in cutoffs]
    variants += [(first, "rerun", timeline), (first, "future-altered", mutate_future(timeline, first))]
    results, failures, rows = {}, [], []
    for cutoff, variant, source in variants:
        key = f"{cutoff}-{variant}"
        base = workspace / key
        off = arm_type("off", base, None, None)
        probe = materialize(off, source, cutoff)
        baseline = {probe["change"]: off.context(probe, recall=False)}
        off_data, off_text, off_calls = baseline[probe["change"]]
        if "memory" in off_data or context_parts(off_text)[1] or any(
            call["events"] or call["calls"] for call in off_calls
        ):
            failures.append(f"{key}/off: unexpected memory, call or receipt")
        off_rows = [{"arm": "timeline:off", "intent": probe["intent"], "surface": call["surface"],
                     **call.get("stdout_size", size("")),
                     "shown": [], "useful": probe["expect"], "harmful": probe["forbid"],
                     "no_match": probe.get("no_match", False), "seconds": call["seconds"]} for call in off_calls]
        results[key] = {"off": {"ranks": normalized({"surfaces": off_rows})}}
        if variant == "original":
            rows.extend(off_rows)
        for name in (arm for arm in arms if arm != "off"):
            command, environment = providers[name]
            arm = arm_type(name, base, command, None, environment)
            probe = materialize(arm, source, cutoff)
            # The full label key is for scoring after retrieval; never use it to build the prefix.
            scenario = {"history": [event["history"] for event in source["timeline"] if "history" in event]}
            result = probe_arm(arm, baseline, probe, scenario, budget, native=native)
            flushed = drain(arm, verify_export=True)
            results[key][name] = {"ranks": normalized(result), "flushed": flushed}
            problems = [check for check, ok in result["checks"].items() if not ok]
            for row in result["surfaces"]:
                if set(row["useful"]) - set(row["shown"]):
                    problems.append(f"{row['surface']}: required prior lesson absent")
                if variant == "original":
                    rows.append({**row, "arm": f"timeline:{name}"})
            if arm.warnings or problems or flushed["errors"]:
                failures.append(f"{key}/{name}: {arm.warnings + problems + flushed['errors']}")
    for name in results[f"{first}-original"]:
        failures += [f"{name}: {error}" for error in compare_prefix(
            *(results[f"{first}-{variant}"][name]["ranks"] for variant in ("original", "rerun", "future-altered")))]
    return results, rows, failures
