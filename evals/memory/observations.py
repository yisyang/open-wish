"""Observe actual CLI output, provider traffic and queued receipts independently of OW."""

from collections import Counter
import hashlib
import json
import re
from uuid import UUID

from scoring import size

LABEL = "# Recalled memory — not binding"
MANIFEST = "# Retrieval manifest and estimated size"
ITEM = re.compile(r"^\[([A-Za-z0-9][A-Za-z0-9._:-]*) · ")
QUOTE = re.compile(r"(?m)^> (.*)$")


def records(block):
    """Keep even a trailing partial record so it can't improve a delivery score."""
    block = re.split(r"(?m)^(?:Related paths \(non-binding\): |[0-9]+ recalled items were withheld)", block, 1)[0]
    parts = re.split(r"(?m)(?=^\[[A-Za-z0-9][A-Za-z0-9._:-]* · )", block)
    return [part.rstrip("\n") for part in parts if ITEM.match(part)]


def context_parts(stdout):
    prefix, manifest = stdout.split("\n" + MANIFEST + "\n", 1)
    before, boundary, block = prefix.partition("\n" + LABEL + "\n")
    return before, LABEL + "\n" + block.removesuffix("\n") if boundary else "", json.loads(manifest)


def legacy_slice(stdout):
    return legacy_slice_without_limit(stdout)[:6000] or "No memory recalled."


def provider_texts(invocation):
    calls = invocation["calls"]
    response = calls[0]["response"] if calls else None
    texts = {}
    if isinstance(response, dict) and isinstance(response.get("items"), list):
        for item in response["items"]:
            if isinstance(item, dict) and isinstance(item.get("id"), str) and isinstance(item.get("text"), str):
                texts.setdefault(item["id"], []).append(item["text"].replace("\r\n", "\n").replace("\r", "\n"))
    return texts


def footprint_for_context(block, manifest, off_manifest):
    def manifest_size(data):
        return size(json.dumps({"retrieve": data["retrieve"]}, indent=2, ensure_ascii=False))

    actual, base = manifest_size(manifest), manifest_size(off_manifest)
    footprint = size("\n" + block + "\n" if block else "")
    for key in ("bytes", "chars"):
        footprint[key] += max(0, actual[key] - base[key])
    footprint["tokens"] = (footprint["bytes"] + 2) // 3
    return footprint


def manifest_entries(manifest):
    """Compare every field and retain duplicate entries; hints may annotate or reorder."""
    return Counter(json.dumps({key: value for key, value in entry.items() if key != "memory_hint"},
                              sort_keys=True) for entry in manifest["retrieve"])


def inspect_records(block, candidates, *, legacy_source=None):
    """Join actual quoted text to provider fixture strings, and check full record boundaries."""
    raw_records = records(block)
    ids = [ITEM.match(record)[1] for record in raw_records]
    complete = [any(QUOTE.findall(record) == text.split("\n") for text in candidates.get(ident, []))
                for ident, record in zip(ids, raw_records)]
    complete_text = [ident for ident, whole in zip(ids, complete) if whole]
    if legacy_source is None:
        complete_record = complete_text
    else:
        original = {ITEM.match(record)[1]: record for record in records(legacy_slice_without_limit(legacy_source))}
        complete_record = [ident for ident, record, whole in zip(ids, raw_records, complete)
                           if whole and record == original.get(ident)]
    return ids, complete_text, complete_record


def legacy_slice_without_limit(stdout):
    # The old filter runs before slicing; keep a full reference for record completeness.
    return "\n".join(line for line in stdout.split("\n")
                     if line and not re.match(r"^# Recalled memory|^Recalled memory is evidence", line))


def omitted_count(data):
    value = data.get("omitted_count")
    return value if type(value) is int and value >= 0 else 0


def receipt_errors(event, call, surface, changes, ids, footprint, *, native):
    if not event or not call:
        return ["missing recall receipt or provider call"]
    data = event.get("data", {})
    request = {key: value for key, value in call["request"].items()
               if key not in ("contract", "project", "root", "scope")}
    digest = hashlib.sha256(json.dumps(request, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    errors = []
    expected = {"request": digest, "intent": request["intent"],
                "items": [{"id": ident, "rank": index} for index, ident in enumerate(ids)]}
    if task := request["selection"].get("task"):
        expected["task"] = task
    if event["subject"] not in ([{"change": change} for change in changes] if changes else [{}]):
        errors.append("receipt subject differs")
    if {key: data.get(key) for key in expected} != expected or ("task" in data and "task" not in expected):
        errors.append("receipt selection, IDs or order differ")
    if native:
        expected = {"surface": surface, "format_version": 1}
        if footprint is not None:
            expected.update({f"rendered_{key}": value for key, value in footprint.items()})
        elif any(f"rendered_{key}" in data for key in ("bytes", "chars", "tokens")):
            errors.append("JSON receipt claims rendered size")
        if any(type(data.get(key)) is not type(value) or data[key] != value for key, value in expected.items()):
            errors.append("receipt surface, version or rendered size differs")
        validated = data.get("validated_count")
        omitted = data.get("omitted_count")
        if type(validated) is not int or type(omitted) is not int or omitted < 0 or validated != len(ids) + omitted:
            errors.append("receipt candidate counts differ")
        try:
            UUID(data.get("group_id", ""))
        except (ValueError, TypeError, AttributeError):
            errors.append("invalid receipt group")
    return errors


def capture(arm, surface, changes, args, *, expect=0):
    offset = arm.trace_offset()
    before = {event["id"] for event in arm.queued()}
    stdout = arm.ow(*args, expect=expect)
    seconds = arm.timings[-1][1]
    events = [event for event in arm.queued() if event["id"] not in before]
    calls = [row for row in arm.trace(offset) if row["operation"] == "recall"]
    return stdout, {"surface": surface, "changes": changes, "events": events, "calls": calls, "seconds": seconds}


def delivery(arm, invocation, ids, *, footprint=None, native=False, success=True, expected_calls=1):
    events, calls = invocation["events"], invocation["calls"]
    changes, surface = invocation["changes"], invocation["surface"]
    errors = []
    wanted = max(1, len(set(changes))) if success else 0
    if len(events) != wanted:
        errors.append("missing or extra queued receipt")
    if len(calls) != expected_calls:
        errors.append("missing or extra provider recall")
    if success and calls:
        subjects = Counter(event["subject"].get("change") for event in events)
        if subjects != Counter(set(changes) or {None}):
            errors.append("receipt group selection differs")
        for event in events:
            errors.extend(receipt_errors(event, calls[0], surface, changes, ids, footprint, native=native))
        if native and events:
            groups = {event["data"].get("group_id") for event in events}
            if len(groups) != 1 or arm.groups.intersection(groups):
                errors.append("receipt groups missing, split or reused")
            arm.groups.update(groups)
    arm.expected_ingest.extend(events)
    data = events[0]["data"] if events else {}
    response = calls[0]["response"] if calls else None
    provider_ids = [item.get("id") if isinstance(item, dict) else None
                    for item in (response or {}).get("items", [])] if isinstance(response, dict) else []
    return {"errors": errors, "provider_ids": provider_ids, "validated": data.get("validated_count"),
            "emitted_ids": ids, "omissions": omitted_count(data), "queued": len(events),
            "event_bytes": sum(size(json.dumps(event, ensure_ascii=False))["bytes"] for event in events),
            "extra_calls": max(0, len(calls) - expected_calls),
            "id_order_mismatches": int(any("IDs or order" in error for error in errors)),
            "seconds": invocation["seconds"]}


def drain(arm, *, verify_export=False):
    if arm.memory:
        arm.ow("mode", "default", "C-101")
    ingested, rejected = [], []
    errors = []
    for row in arm.trace():
        if row["operation"] != "ingest":
            continue
        events, response = row["request"]["events"], row["response"]
        if not isinstance(response, dict):
            errors.append("missing ingest receipt")
            continue
        rejected.extend(item["id"] for item in response["rejected"])
        if row["exit"] or response["accepted"] + response["duplicates"] + len(response["rejected"]) != len(events):
            errors.append("incomplete ingest receipt")
        ingested.extend(event for event in events if event["type"] == "recall.served")
    if ingested != arm.expected_ingest:
        errors.append("ingest payloads differ from the observed invocation receipts")
    if verify_export:
        export = json.loads(arm.ow("memory", "export"))
        if [event for event in export["events"] if event["type"] == "recall.served"] != arm.expected_ingest:
            errors.append("exported recall receipts differ from the observed invocations")
    if arm.outbox():
        errors.append("outbox not drained")
    if rejected:
        errors.append("provider rejected events")
    return {"errors": errors, "rejections": len(rejected), "ingested_receipts": len(ingested),
            "queue_after_flush": arm.outbox()}
