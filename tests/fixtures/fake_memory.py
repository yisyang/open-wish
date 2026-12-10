"""A scriptable ow-memory/1 provider for tests.

FAKE_MEMORY_DIR holds calls.jsonl (every call, appended) and an optional script.json:
{"<operation>": {"exit": 0, "response": {...}, "raw": "text instead of JSON", "sleep": 0}}.
"""

import json
import os
from pathlib import Path
import sys
import time

directory = Path(os.environ["FAKE_MEMORY_DIR"])
contract, operation = sys.argv[1], sys.argv[2]
request = json.loads(sys.stdin.read() or "{}")
with (directory / "calls.jsonl").open("a", encoding="utf-8") as log:
    log.write(json.dumps({"contract": contract, "op": operation, "request": request}) + "\n")
script = json.loads((directory / "script.json").read_text()) if (directory / "script.json").exists() else {}
step = script.get(operation, {})
time.sleep(step.get("sleep", 0))
defaults = {
    "handshake": {"contract": 1, "provider": "fake", "version": "0", "capabilities": [], "model_calls": False,
                  "data_leaves_machine": False},
    "ingest": {"accepted": len(request.get("events", [])), "duplicates": 0, "rejected": []},
    "recall": {"items": [], "retrieve_hints": [], "related_paths": [], "provider": {"name": "fake"}},
    "proposals": {"proposals": []},
    "forget": {"forgotten": request.get("ids", []), "erasure": "done"},
    "status": {"items": {"active": 0}, "erasure": "done"},
    "export": {"format": "fake/1", "events": []},
}
if "raw" in step:
    print(step["raw"])
else:
    print(json.dumps(step.get("response", defaults.get(operation, {}))))
sys.exit(step.get("exit", 0))
