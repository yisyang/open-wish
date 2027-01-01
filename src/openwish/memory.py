"""Optional memory provider (ow-memory/1): outcome events out, recalled evidence in.

Memory is off unless config.json opts in, and never binding: recalled items are shown
as quoted evidence after the current needs, which recall can never remove or shorten.
A provider is a name in the project and a command in the user's own configuration, so
cloning a repository never makes OW run code. Every provider failure degrades to a
warning; events wait in a per-project outbox outside the repository until delivered.
"""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import unicodedata
import uuid

try:
    import fcntl
except ImportError:  # Windows: one OW process per project at a time
    fcntl = None

from .memory_render import NOTE, annotation, candidate_cost, normalize_lines, pack_text, prioritize
from .model import review_needs
from .repository import git, is_repository
from .storage import WishError, contained, read_json, write_json

CONTRACT = 1
TIMEOUTS = {"handshake": 3, "ingest": 5, "recall": 10, "feedback": 5, "forget": 10, "proposals": 5,
            "resolve": 5, "export": None, "status": 5, "affected": 10}
SCOPES = ("local", "team")
INTENTS = ("intake", "design", "plan", "implement", "review", "coordinate", "adhoc")
KINDS = ("pitfall", "tool-quirk", "context-hint", "plan-miss", "round-lesson", "preference")
VERDICTS = ("helpful", "misleading", "wrong", "merged", "outdated")
STATUSES = ("active", "stale", "contested", "pointer")
MAX_TEXT = 1000
DEFAULT_BUDGET = 4000
BATCH = 200
RELATED = 10
NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
PROJECT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")


@dataclass(frozen=True)
class RecallDisplay:
    data: dict
    text: str


class Unavailable(Exception):
    """The provider could not serve this call; the caller degrades and warns."""


def memory_errors(config):
    """Config errors for the optional `memory` key."""
    if "memory" not in config:
        return []
    value = config["memory"]
    if not isinstance(value, dict):
        return ["config: memory must be a table with provider, contract and project"]
    errors = []
    if not isinstance(value.get("provider"), str) or not NAME.fullmatch(value["provider"]):
        errors.append("config: memory.provider must be a provider name (lowercase letters, digits, '.', '_', '-')")
    if value.get("contract") != CONTRACT:
        errors.append(f"config: memory.contract must be {CONTRACT}")
    if not isinstance(value.get("project"), str) or not PROJECT_ID.fullmatch(value["project"]):
        errors.append("config: memory.project must be a stable project ID")
    budget = value.get("recall_token_budget", DEFAULT_BUDGET)
    if type(budget) is not int or budget < 0:
        errors.append("config: memory.recall_token_budget must be a nonnegative integer")
    if value.get("scope", "local") not in SCOPES:
        errors.append("config: memory.scope must be local or team")
    if type(value.get("enabled", True)) is not bool:
        errors.append("config: memory.enabled must be true or false")
    return errors


def settings(config):
    """The memory settings when memory is on; None when absent, disabled or unclear."""
    value = config.get("memory")
    return value if isinstance(value, dict) and value.get("enabled", True) is True else None


def off_message(config):
    if isinstance(config.get("memory"), dict):
        return "Memory is disabled for this project; turn it back on with 'ow memory enable'."
    return "Memory is off for this project; opt in with 'ow memory enable'."


def state_base():
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "openwish" / "memory"


def enable(root, config, provider=None, scope=None, budget=None):
    """Opt in or back in. Existing settings, including the project ID, are kept unless overridden."""
    current = config.get("memory") if isinstance(config.get("memory"), dict) else {}
    memory = {"provider": provider or current.get("provider") or "owm", "contract": CONTRACT,
              "project": current.get("project") or str(uuid.uuid4()),
              "recall_token_budget": budget if budget is not None else current.get("recall_token_budget",
                                                                                   DEFAULT_BUDGET),
              "scope": scope or current.get("scope") or "local", "enabled": True}
    errors = memory_errors({"memory": memory})
    if errors:
        raise WishError("; ".join(errors))
    write_json(contained(root, "openwish/config.json"), {**config, "memory": memory})
    return memory


def disable(root, config):
    """Turn memory off and keep its settings, so enabling again reuses the same memory."""
    current = config.get("memory")
    if not isinstance(current, dict):
        raise WishError("Memory is not set up for this project.")
    memory = {**current, "enabled": False}
    write_json(contained(root, "openwish/config.json"), {**config, "memory": memory})
    return memory


def remove(root, config):
    """Drop the memory settings and this project's local outbox; erasing provider data is the caller's."""
    current = config.get("memory")
    if not isinstance(current, dict):
        raise WishError("Memory is not set up for this project.")
    write_json(contained(root, "openwish/config.json"), {k: v for k, v in config.items() if k != "memory"})
    project = current.get("project")
    if isinstance(project, str) and PROJECT_ID.fullmatch(project):
        shutil.rmtree(state_base() / project, ignore_errors=True)
    return current


REFERENCE_PROVIDER = "owm"
INSTALL_HINT = "install it with 'uv tool install ow-memory-manager'"


def provider_command(name, root=None):
    """The user's command for a provider name: OW_MEMORY_COMMAND, else their memory.json,
    else, for the reference provider only, its executable on PATH."""
    if os.environ.get("OW_MEMORY_COMMAND"):
        return shlex.split(os.environ["OW_MEMORY_COMMAND"])
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    path = base / "openwish" / "memory.json"
    command = None
    if path.is_file():
        try:
            command = read_json(path).get("providers", {}).get(name)
        except (WishError, AttributeError):
            command = None
    if isinstance(command, str) and command.strip():
        return shlex.split(command)
    if isinstance(command, list) and command and all(isinstance(part, str) and part for part in command):
        return command
    return reference_on_path(root) if name == REFERENCE_PROVIDER else None


def reference_on_path(root=None):
    """`owm` from absolute PATH entries outside the project, so a repository can't supply it.

    Only the reference provider's own name resolves this way: a provider name in
    config.json never becomes an arbitrary program.
    """
    inside = Path(root).resolve() if root else None
    entries = []
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry or not os.path.isabs(entry):
            continue
        resolved = Path(entry).resolve()
        if inside and (resolved == inside or inside in resolved.parents):
            continue
        entries.append(entry)
    found = shutil.which(REFERENCE_PROVIDER, path=os.pathsep.join(entries)) if entries else None
    return [found] if found else None


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def provider_error(value, limit, default=""):
    """Keep provider diagnostics on one line without terminal controls."""
    if not isinstance(value, str):
        return default
    return "".join(char if char.isprintable() else " " for char in value[:limit])


class Memory:
    """One OW command's view of the provider: handshake once, warn once per message."""

    def __init__(self, root, config, *, stderr=None):
        self.root = Path(root).resolve()
        self.settings = settings(config)
        self.stderr = stderr or sys.stderr
        self.warned = set()
        self.info = None
        self.items = {}   # event ID -> item ID, from providers whose ingest reply names them
        self.refused = {}  # event ID -> the provider's reason, for events it rejected
        if self.settings:
            self.project = self.settings["project"]
            self.command = provider_command(self.settings["provider"], self.root)
            self.state_dir = state_base() / self.project

    @property
    def enabled(self):
        return bool(self.settings)

    @property
    def budget(self):
        return self.settings.get("recall_token_budget", DEFAULT_BUDGET)

    def warn(self, message):
        if message not in self.warned:
            self.warned.add(message)
            print(f"ow: memory: {message}", file=self.stderr)

    # ------------------------------------------------------------------ transport
    def _run(self, operation, request):
        if not self.command:
            name = self.settings["provider"]
            hint = f"{INSTALL_HINT}, " if name == REFERENCE_PROVIDER else ""
            raise Unavailable(f"no command is mapped for provider '{name}'; {hint}set "
                              "OW_MEMORY_COMMAND or add it to $XDG_CONFIG_HOME/openwish/memory.json. "
                              "Memory is off for this command")
        payload = {"contract": CONTRACT, "project": self.project, "root": str(self.root),
                   "scope": self.settings.get("scope", "local"), **request}
        try:
            result = subprocess.run([*self.command, f"ow-memory/{CONTRACT}", operation],
                                    input=json.dumps(payload), capture_output=True, text=True,
                                    timeout=TIMEOUTS[operation])
        except subprocess.TimeoutExpired as error:
            raise Unavailable(f"{operation} timed out after {TIMEOUTS[operation]} s") from error
        except UnicodeError as error:
            raise Unavailable(f"{operation} returned invalid text") from error
        except OSError as error:
            raise Unavailable(f"cannot start provider '{self.command[0]}': {error}") from error
        try:
            response = json.loads(result.stdout) if result.stdout.strip() else {}
        except (ValueError, RecursionError) as error:
            raise Unavailable(f"{operation} returned invalid JSON") from error
        if not isinstance(response, dict):
            raise Unavailable(f"{operation} returned {type(response).__name__}, not an object")
        if result.returncode != 0:
            kind = {2: "rejected the request", 3: "is unavailable"}.get(result.returncode,
                                                                         f"failed (exit {result.returncode})")
            detail = provider_error(response.get("error"), 300)
            raise Unavailable(f"{operation}: provider {kind}" + (f": {detail}" if detail else ""))
        return response

    def handshake(self):
        if self.info is None:
            info = self._run("handshake", {})
            if info.get("contract") != CONTRACT:
                raise Unavailable(f"provider speaks contract {info.get('contract')!r}, OW speaks {CONTRACT}")
            self.info = info
        return self.info

    def call(self, operation, request):
        self.handshake()
        return self._run(operation, request)

    # ------------------------------------------------------------------ outbox
    def _state(self):
        """The outbox sequence, review attempts, and each checkout's last-sent needs and statuses.

        Worktrees of one project share this state, but each branch has its own view of needs
        and changes, so each checkout keeps its own baseline: one branch never reports
        another's needs as removed or flips another's change statuses.
        """
        path = self.state_dir / "state.json"
        state = None
        if path.is_file():
            try:
                state = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                self.warn(f"outbox state unreadable; resending a full snapshot ({path})")
        if not isinstance(state, dict):
            state = {}
        if "checkouts" not in state:   # 1.0.0rc10-rc11: one baseline, adopted by this checkout
            legacy = {k: state.get(k) or {} for k in ("needs", "changes")}
            state = {"seq": state.get("seq", 0), "attempts": state.get("attempts") or {},
                     "checkouts": {str(self.root): legacy} if any(legacy.values()) else {}}
        return state

    def _save(self, state):
        state["checkouts"] = {key: value for key, value in state["checkouts"].items()
                              if key == str(self.root) or Path(key).is_dir()}
        write_json(self.state_dir / "state.json", state)

    @contextmanager
    def transaction(self):
        """Read, change and save the outbox state while holding the project's lock."""
        self.state_dir.mkdir(parents=True, exist_ok=True)
        with open(self.state_dir / "lock", "a+") as lock:
            if fcntl:
                fcntl.flock(lock, fcntl.LOCK_EX)
            state = self._state()
            yield state
            self._save(state)

    def _head(self):
        if not is_repository(self.root):
            return None
        try:
            return git(self.root, "rev-parse", "HEAD").decode().strip() or None
        except (OSError, subprocess.SubprocessError):
            return None

    def emit(self, state, type_, subject, data):
        """Queue one event; its ID covers the outbox sequence, so a repeated transition is a new event."""
        state["seq"] += 1
        event = {"contract": CONTRACT, "type": type_, "at": now(), "project": self.project,
                 "head": self._head(), "subject": subject, "data": data}
        event["id"] = digest([type_, subject, data, self.project, state["seq"]])
        write_json(self.state_dir / "outbox" / f"{state['seq']:010d}.json", event)
        return event

    def pending(self):
        directory = self.state_dir / "outbox"
        return sorted(directory.glob("*.json")) if directory.is_dir() else []

    @contextmanager
    def delivery(self):
        """One consumer per project. Other commands can still enqueue during provider I/O."""
        self.state_dir.mkdir(parents=True, exist_ok=True)
        with open(self.state_dir / "delivery.lock", "a+") as lock:
            if fcntl:
                fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def submit(self, type_, subject, data):
        """Keep a parallel flush from consuming this command's item ID or refusal."""
        with self.delivery():
            event = self.queue(type_, subject, data)
            return event, self._flush()

    def flush(self):
        """Deliver queued events at least once; anything undelivered stays for the next command."""
        with self.delivery():
            return self._flush()

    def forget(self, request):
        with self.delivery():
            if not self._flush():
                raise WishError("Queued events could not be delivered, so forgetting would miss them; retry.")
            return self.call("forget", request)

    def _flush(self):
        files = self.pending()
        for start in range(0, len(files), BATCH):
            chunk = files[start:start + BATCH]
            events = []
            for path in chunk:
                try:
                    events.append(json.loads(path.read_text(encoding="utf-8")))
                except (OSError, json.JSONDecodeError):
                    self.warn(f"dropping unreadable outbox entry {path.name}")
                    path.unlink(missing_ok=True)
            if not events:
                continue
            try:
                response = self.call("ingest", {"events": events})
                rejected = ingest_receipt(response, events)
            except Unavailable as error:
                self.warn(f"{error}; {len(files) - start} events wait in the outbox")
                return False
            refused = {r["id"]: provider_error(r.get("error"), 200, "rejected") or "rejected" for r in rejected}
            items = response.get("items")
            if isinstance(items, dict):
                eligible = {event["id"] for event in events if event["type"] == "observation"} - refused.keys()
                self.items.update({k: v for k, v in items.items()
                                   if k in eligible and isinstance(v, str) and ITEM_ID.fullmatch(v)})
            self.refused.update(refused)
            if refused:
                self.warn(f"provider rejected {len(refused)} events: "
                          + "; ".join(reason[:120] for reason in list(refused.values())[:3]))
            for path in chunk:
                path.unlink(missing_ok=True)
        return True

    # ------------------------------------------------------------------ events from OW state
    def sync(self, project):
        with self.transaction() as state:
            self._sync(project, state)

    def _sync(self, project, state):
        """Queue need and change transitions since this checkout last sent its state."""
        from .workflow import digest as short_digest
        checkouts = state["checkouts"]
        baseline = checkouts.get(str(self.root))
        if baseline is None:
            known = bool(checkouts)
            baseline = checkouts[str(self.root)] = {"needs": {}, "changes": {}}
            if known:   # a new worktree of a project already sent: adopt its view silently
                baseline["needs"] = {key: short_digest({"meta": need["meta"], "body": need["body"]})
                                     for key, need in project["needs"].items()}
                baseline["changes"] = {key: change["meta"].get("status")
                                       for key, change in project["changes"].items()}
                return
        sent, changed, retired, added = baseline["needs"], [], [], []
        for key, need in sorted(project["needs"].items()):
            value = short_digest({"meta": need["meta"], "body": need["body"]})
            if sent.get(key) != value:
                (changed if key in sent else added).append(key)
                sent[key] = value
            if need["meta"].get("currency") == "retired" and key in changed + added:
                retired.append(key)
        removed = sorted(set(sent) - set(project["needs"]))
        for key in removed:
            del sent[key]
        if changed or added or removed:
            needs = [{"id": key, "digest": sent[key], "currency": project["needs"][key]["meta"].get("currency"),
                      "relations": [{"kind": r.get("kind"), "need": r.get("need")}
                                    for r in project["needs"][key]["meta"].get("relations", []) if isinstance(r, dict)],
                      "references": list(project["needs"][key]["meta"].get("references", []))}
                     for key in sorted(changed + added)]
            self.emit(state, "need.snapshot", {"needs": sorted(changed + added)},
                      {"needs": needs, "added": sorted(added), "modified": sorted(set(changed) - set(retired)),
                       "retired": sorted(retired + removed)})
        statuses = baseline["changes"]
        for key in set(statuses) - set(project["changes"]):
            del statuses[key]
        for key, change in sorted(project["changes"].items()):
            status = change["meta"].get("status")
            before = statuses.get(key)
            if before != status:
                self.emit(state, "change.status", {"change": key, "needs": change["meta"].get("needs", [])},
                          {"from": before, "to": status, "mode": change["meta"].get("mode")})
                statuses[key] = status

    def record(self, project, command, args, result):
        """Queue the state transitions one completed OW command caused, then its own events."""
        with self.transaction() as state:
            self._sync(project, state)
            self._record(state, project, command, args, result)

    def _record(self, state, project, command, args, result):
        changes = project["changes"]
        subject = lambda key: {"change": key, "needs": changes[key]["meta"].get("needs", [])} \
            if key in changes else {"change": key}
        if command == "task" and args.status == "done":
            key = args.task.split("/", 1)[0]
            task = next((t for t in project["tasks"] if t.get("id") == args.task), {})
            files = [f for f in task.get("files", []) if isinstance(f, str) and f.strip()]
            self.emit(state, "task.completed", subject(key),
                      {"task": args.task, "kind": task.get("kind", "agent"), "files": files})
        elif command == "record-review":
            attempt = state["attempts"].get(args.change, 0) + 1
            state["attempts"][args.change] = attempt
            dispositions = {}
            for item in result.get("handoff") or []:
                if isinstance(item, dict):
                    kind = str(item.get("disposition"))
                    dispositions[kind] = dispositions.get(kind, 0) + 1
            self.emit(state, "review.recorded", subject(args.change),
                      {"verdict": result["verdict"], "attempt": attempt, "checks": len(result["checks"]),
                       "handoff": dispositions, "affected": result["affected"]})
        elif command == "close":
            for key in dict.fromkeys(args.changes):
                self.emit(state, "change.closed", subject(key), {"closed_by": args.by})
        elif command == "clean" and not args.dry_run:
            for key in result["changes"]:
                handoffs = [{"destinations": list(item.get("destinations", []))}
                            for item in result["handoff"].get(key, []) if isinstance(item, dict)]
                destinations = sorted({d for h in handoffs for d in h["destinations"]})
                self.emit(state, "change.disposed", {"change": key},
                          {"destinations": destinations, "handoffs": handoffs})
                for baseline in state["checkouts"].values():
                    baseline["changes"].pop(key, None)
                state["attempts"].pop(key, None)
        elif command == "run-check":
            code, text = result
            status = text.split(" ", 1)[0] if text else "FAIL"
            self.emit(state, "check.result", {},
                      {"name": args.name, "command": digest(args.argv)[:16], "status": status,
                       "attempts": args.attempts, "exit_code": code})

    def queue(self, type_, subject, data):
        with self.transaction() as state:
            return self.emit(state, type_, subject, data)

    # ------------------------------------------------------------------ recall
    def recall(self, project, retrieve, *, selection=(), intent="adhoc", query="", files=(), snapshot, surface):
        """Ask once, choose what the surface can show, and queue that exact selection."""
        if intent not in INTENTS:
            raise WishError(f"Unknown intent {intent}; use one of {', '.join(INTENTS)}")
        changes = list(dict.fromkeys(key for key in selection if key in project["changes"]))
        needs = [key for key in selection if key in project["needs"]]
        tasks = [t for t in project["tasks"] if t["change"] in changes and t.get("status") != "done"]
        if files and len(changes) == 1:
            # Round task packs name their files, not the task ID. Do not seed an
            # unrelated sibling's files and title when the paths identify the work.
            selected = set(files)
            matching = [t for t in tasks if any(f in selected for f in t.get("files", []) if isinstance(f, str))]
            if matching:
                tasks = matching
        task_files = [f for t in tasks for f in t.get("files", []) if isinstance(f, str)]
        linked = sorted(set(needs) | {n for c in changes for n in review_needs(project, c)})
        from .workflow import digest as short_digest
        query = query or default_query(project, changes, needs, tasks)
        request = {
            "head": self._head(), "intent": intent,
            "selection": {"changes": changes, "needs": sorted(set(needs) | {
                n for c in changes for n in project["changes"][c]["meta"].get("needs", [])}),
                **({"task": tasks[0]["id"]} if len(tasks) == 1 else {})},
            "files": sorted(set(task_files) | set(files)),
            "query": query or "",
            "need_digests": {n: short_digest({"meta": project["needs"][n]["meta"], "body": project["needs"][n]["body"]})
                             for n in linked},
            "retrieve": [{"path": r["path"], "category": r["category"]} for r in retrieve],
            "budget_tokens": self.budget,
        }
        self.sync(project)
        self.flush()
        response = self.call("recall", request)
        annotated = list(retrieve)
        output, validated, footprint = validate_recall(project, response, request, linked, annotated, snapshot, surface)
        served = [{"id": item["id"], "rank": rank} for rank, item in enumerate(output.data["items"])]
        receipt = {"request": digest(request)[:16], "items": served, "intent": intent,
                   **({"task": request["selection"]["task"]} if "task" in request["selection"] else {}),
                   "group_id": str(uuid.uuid4()), "surface": surface, "format_version": 1,
                   "validated_count": validated, "omitted_count": validated - len(served), **footprint}
        with self.transaction() as state:
            for change in changes or [None]:
                self.emit(state, "recall.served", {"change": change} if change else {}, receipt)
        retrieve[:] = annotated
        return output


def ingest_receipt(response, events):
    """Only discard a batch when the provider accounted for every event."""
    accepted, duplicates, rejected = (response.get(k) for k in ("accepted", "duplicates", "rejected"))
    if (type(accepted) is not int or accepted < 0 or type(duplicates) is not int or duplicates < 0
            or not isinstance(rejected, list) or accepted + duplicates + len(rejected) != len(events)):
        raise Unavailable("ingest returned an incomplete receipt")
    remaining = {e["id"] for e in events}
    for row in rejected:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or row["id"] not in remaining:
            raise Unavailable("ingest returned an invalid rejection")
        remaining.remove(row["id"])
    return rejected


def default_query(project, changes, needs, tasks):
    """Without a query, describe the selection by its titles so recall can rank by meaning."""
    titles = [project["changes"][c]["meta"].get("title", "") for c in changes]
    titles += [t.get("title", "") for t in tasks]
    if not changes:
        titles += [project["needs"][n]["meta"].get("title", "") for n in needs]
    return ". ".join(dict.fromkeys(t.strip() for t in titles if isinstance(t, str) and t.strip()))[:4000]


def visible(snapshot, root):
    return {p.relative_to(root).as_posix() for p in snapshot["files"]}


def finite_score(value):
    return type(value) in (int, float) and -sys.float_info.max <= value <= sys.float_info.max


def inline(value):
    return isinstance(value, str) and all(
        char.isprintable() or char in "\u200c\u200d" or unicodedata.category(char) == "Zs"
        for char in value
    )


def validate_recall(project, response, request, linked, retrieve, snapshot, surface):
    """Validate before fitting; one safe provider ID can only be considered once."""
    files = visible(snapshot, project["root"])
    directories = {"/".join(path.split("/")[:i]) for path in files for i in range(1, path.count("/") + 1)}
    retired = {k for k, n in project["needs"].items() if n["meta"].get("currency") == "retired"}
    items, library, dropped, seen = [], [], [], set()
    raw = response.get("items") if isinstance(response.get("items"), list) else []
    raw_library = response.get("library") if isinstance(response.get("library"), list) else []
    for item, is_library in [(item, False) for item in raw] + [(item, True) for item in raw_library[:2]]:
        reason = item_problem(item, files, directories, project, retired, linked)
        if reason is None and is_library:
            if not item["id"].startswith("lib:") or len(item["id"]) == 4:
                reason = "invalid library id"
            elif item["kind"] != "context-hint":
                reason = "invalid library kind"
            elif any(item.get("anchors", {}).get(key) for key in ("paths", "needs", "changes")):
                reason = "library item has anchors"
        if reason is None and item["id"] in seen:
            reason = "duplicate"
        if reason:
            ident = item.get("id") if isinstance(item, dict) else None
            dropped.append({"id": ident if inline(ident) or type(ident) is int else None, "reason": reason})
            continue
        seen.add(item["id"])
        safe = {key: item[key] for key in ("id", "kind", "text", "evidence", "score", "confidence",
                                         "status", "last_confirmed") if key in item}
        if "anchors" in item:
            safe["anchors"] = {key: item["anchors"][key] for key in ("paths", "needs", "changes")
                               if key in item["anchors"]}
        (library if is_library else items).append({**safe, "estimated_tokens": item.get("estimated_tokens", 0)})

    hints, related = recall_extras(response, files, retrieve)
    budget = request["budget_tokens"]
    text, footprint = "", {}
    if surface.endswith("-json"):
        chosen, spent = [], 0
        for item in library + items:
            cost = candidate_cost(item)
            if spent + cost > budget:
                dropped.append({"id": item["id"], "reason": "over budget"})
                continue
            chosen.append(item)
            spent += cost
        selected = [item for item in items + library if item in chosen]
        for index, entry in enumerate(retrieve):
            if entry["path"] in hints:
                retrieve[index] = annotation(entry, hints[entry["path"]])
        prioritize(retrieve)
    else:
        selected, text, footprint = pack_text(items, budget, surface, request["files"], library=library, retrieve=retrieve,
                                               hints=hints, related=related, withheld=len(dropped))
        spent = sum(candidate_cost(item) for item in selected)
    provider = response.get("provider") if isinstance(response.get("provider"), dict) else {}
    data = {"items": selected, "related_paths": related, "dropped": dropped,
            "provider": {key: provider[key] for key in ("name", "version", "index_head")
                         if key in provider and (provider[key] is None or inline(provider[key]))},
            "budget_tokens": budget, "estimated_tokens": spent, "note": NOTE}
    return RecallDisplay(data, text), len(items) + len(library), footprint


def listed_note(row):
    """A note safe to print. Its paths may be gone: that is why it is listed."""
    return (isinstance(row, dict) and isinstance(row.get("id"), str) and bool(ITEM_ID.fullmatch(row["id"]))
            and row.get("kind") in KINDS and isinstance(row.get("text"), str) and bool(row["text"].strip())
            and len(row["text"]) <= MAX_TEXT + 200
            and all(inline(line.replace("\t", "")) for line in normalize_lines(row["text"]).split("\n"))
            and isinstance(row.get("paths"), list) and all(inline(path) for path in row["paths"]))


def recall_extras(response, files, retrieve):
    """Only real paths and printable inline annotations may reach a surface."""
    paths = {r["path"] for r in retrieve}
    hints = {}
    raw_hints = response.get("retrieve_hints")
    for hint in raw_hints if isinstance(raw_hints, list) else []:
        if (isinstance(hint, dict) and inline(hint.get("path")) and hint["path"] in paths
                and finite_score(hint.get("score")) and all(inline(hint.get(key, "")) for key in ("section", "reason"))):
            hints[hint["path"]] = {"score": float(hint["score"]),
                                   **{key: hint[key][:200] for key in ("section", "reason") if hint.get(key)}}
    related = []
    raw_related = response.get("related_paths")
    for row in raw_related if isinstance(raw_related, list) else []:
        if (isinstance(row, dict) and inline(row.get("path")) and row["path"] in files and row["path"] not in paths
                and row["path"] not in {r["path"] for r in related} and inline(row.get("reason", ""))
                and (row.get("score") is None or finite_score(row["score"]))):
            related.append({"path": row["path"], "score": row.get("score"), "reason": row.get("reason", "")[:200]})
            if len(related) == RELATED:
                break
    return hints, related


def item_problem(item, files, directories, project, retired, linked):
    if not isinstance(item, dict):
        return "not an object"
    if not isinstance(item.get("id"), str) or not ITEM_ID.fullmatch(item["id"]):
        return "invalid id"
    if item.get("kind") not in KINDS:
        return "unknown kind"
    if item.get("status") not in STATUSES:
        return "unknown status"
    if item["status"] == "stale":
        return "stale"
    if not isinstance(item.get("text"), str) or not item["text"].strip() or len(item["text"]) > MAX_TEXT + 200:
        return "invalid text"
    if not all(inline(line.replace("\t", "")) for line in normalize_lines(item["text"]).split("\n")):
        return "unsafe text controls"
    if type(item.get("estimated_tokens", 0)) is not int or item.get("estimated_tokens", 0) < 0:
        return "invalid estimated_tokens"
    if any(not finite_score(item[k]) for k in ("score", "confidence") if k in item):
        return "invalid score or confidence"
    if item.get("last_confirmed") is not None and not inline(item["last_confirmed"]):
        return "invalid last_confirmed"
    evidence = item.get("evidence", [])
    if not isinstance(evidence, list) or not all(e and inline(e) for e in evidence):
        return "invalid evidence"
    anchors = item.get("anchors", {})
    if not isinstance(anchors, dict) or not all(
        isinstance(anchors[key], list) and all(inline(value) for value in anchors[key])
        for key in ("paths", "needs", "changes") if key in anchors
    ):
        return "invalid anchors"
    paths, needs = anchors.get("paths", []), anchors.get("needs", [])
    for path in paths:
        if path not in files and path not in directories:
            return f"anchor path not in the repository: {path}"
    for need in needs:
        if need not in project["needs"]:
            return f"unknown need {need}"
    if needs and not paths and all(n in retired and n not in linked for n in needs):
        return "anchored only to retired needs"
    return None
