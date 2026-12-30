"""Prints every planned task with its files; the planner runs it before a round starts."""

import json
from pathlib import Path

for path in sorted(Path("openwish/changes").glob("*/tasks.json")):
    for task in json.loads(path.read_text())["tasks"]:
        print(task["id"], task["title"], *task["files"], sep="\n  ")
