"""OpenWish's deterministic CLI for needs and disposable execution."""

import argparse
import json
from pathlib import Path
import shlex
import sys

from . import __version__
from .budgets import check_budgets
from .checks import run_check
from .context import context_data
from .integrations import HARNESSES, install_skills, installed_harnesses, require_current_cli
from . import memory
from .model import TASK_STATES, need_graph, ready_tasks, unplanned_changes
from .repository import cached_snapshots, project_files, repository_snapshot
from .scaffold import initialize, new_artifact
from .sections import read_sections
from .storage import (SCHEMA_VERSION, WishError, contained, load_project, project_config, project_root,
                      read_json, repository_file)
from .outdated import outdated_data, outdated_text
from .terminal import confirm_downgrade, select_harnesses
from .trace import mentions, reference_warnings, trace_data
from .validation import knowledge_warnings, validate
from .views import status_data, summary
from .workflow import clean_changes, close_changes, factory_handoff, record_review, set_mode, set_task


def parser():
    cli = argparse.ArgumentParser(prog="ow", description="OpenWish — Need-Driven Development")
    cli.add_argument("--version", action="version", version=f"OpenWish {__version__}")
    cli.add_argument("--root", type=Path, help="Project directory (also discovered from parents)")
    commands = cli.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Select harnesses and initialize or update their OW skills")
    init.add_argument("path", nargs="?", type=Path, default=Path.cwd())
    init.add_argument("--harness", choices=HARNESSES, nargs="+", action="extend",
                      help="One or more harnesses; omit for the terminal multi-select")
    skills = commands.add_parser("skills", help="Install or update skills using version-aware replacement")
    skills.add_argument("--harness", choices=HARNESSES, nargs="+", action="extend", required=True)
    new = commands.add_parser("new", help="Create a durable need or disposable change")
    new.add_argument("kind", choices=("need", "change"))
    new.add_argument("id")
    new.add_argument("--title", required=True)
    new.add_argument("--need", action="append", default=[], dest="needs", help="Need addressed by a change; repeatable")
    new.add_argument("--fast-forward", action="store_true", help="Explicitly delegate final acceptance for this change")
    new.add_argument("--after", action="append", default=[], help="Change whose result this one builds on; repeatable")
    check = commands.add_parser("check", help="Validate artifacts, references, task dependencies, and budgets")
    check.add_argument("--json", action="store_true")
    check.add_argument("--artifacts-only", action="store_true")
    status = commands.add_parser("status", help="Show durable needs and disposable work")
    status.add_argument("--json", action="store_true")
    context = commands.add_parser("context", help="Print all current needs, work state, and a retrieval manifest")
    context.add_argument("selection", nargs="*", help="Need or change IDs")
    context.add_argument("--json", action="store_true", help="Complete needs, work state and sized retrieval manifest")
    context.add_argument("--linked", action="store_true",
                         help="Complete content only for the selection's linked and related needs; "
                              "other current needs by title and outcome")
    context.add_argument("--recall", nargs="?", const="", metavar="QUERY",
                         help="Add non-binding memory from the project's provider, optionally for a query")
    context.add_argument("--intent", choices=memory.INTENTS, default="adhoc", help="What the memory is for")
    recall = commands.add_parser("recall", help="Show non-binding memory recalled for a selection")
    recall.add_argument("selection", nargs="*", help="Need or change IDs")
    recall.add_argument("--query", default="", help="Free text describing the task")
    recall.add_argument("--intent", choices=memory.INTENTS, default="adhoc")
    recall.add_argument("--file", action="append", default=[], dest="files", help="Path the task touches; repeatable")
    recall_output = recall.add_mutually_exclusive_group()
    recall_output.add_argument("--json", action="store_true")
    recall_output.add_argument("--pack", choices=("worker",), help="Emit a compact, whole-item worker block")
    add_memory_parser(commands)
    graph = commands.add_parser("graph", help="Derive reasoned need relationships; selections show incident links")
    graph.add_argument("selection", nargs="*", help="Need IDs; default all retained needs")
    graph.add_argument("--json", action="store_true")
    ready = commands.add_parser("ready", help="List ready work and blockers (readiness does not grant authority)")
    ready.add_argument("selection", nargs="*", help="Need or change IDs; default all")
    ready.add_argument("--json", action="store_true")
    task = commands.add_parser("task", help="Set one task's status and evidence")
    task.add_argument("task", help="Qualified task ID, such as C-001/T-001")
    task.add_argument("status", choices=TASK_STATES)
    task.add_argument("--evidence", help="Concise direct evidence; required to mark work done")
    trace = commands.add_parser("trace", help="Derive need → check links from IDs mentioned in code, tests and docs")
    trace.add_argument("selection", nargs="*", help="Need IDs; default all")
    trace.add_argument("--json", action="store_true")
    outdated = commands.add_parser("outdated", help="List memory notes and guide passages a change may have made untrue")
    outdated.add_argument("files", nargs="*", help="Look only at the change to these paths; default all")
    outdated.add_argument("--since", required=True, metavar="REV", help="Branch or commit the change started from")
    outdated.add_argument("--json", action="store_true")
    section = commands.add_parser("section", help="Outline a Markdown doc with sizes, or print sections named PATH#anchor")
    section.add_argument("targets", nargs="+", metavar="PATH[#anchor]", help="Paths relative to the project root")
    run_one = commands.add_parser("run-check", help="Run one check, keep its log and write a short evidence record")
    run_one.add_argument("--name", required=True, help="Record name, such as unit or browser")
    run_one.add_argument("--evidence", required=True, type=Path,
                         help="Directory for the log and record: outside the repository, or ignored by it")
    run_one.add_argument("--attempts", type=int, default=1,
                         help="Runs allowed in all; a failure followed by a pass is FLAKY (exit 4), never PASS")
    run_one.add_argument("argv", nargs="+", metavar="COMMAND", help="The check command, after --")
    report = commands.add_parser("summary", help="Show needs, outcomes, work, and verification")
    report.add_argument("selection", nargs="+", help="Need or change IDs")
    mode = commands.add_parser("mode", help="Set explicitly requested acceptance mode for one active change")
    mode.add_argument("mode", choices=("default", "fast-forward"))
    mode.add_argument("change")
    review = commands.add_parser("record-review", help="Record AI review and direct results for one change")
    review.add_argument("change")
    review.add_argument("--summary", required=True)
    review.add_argument("--check", action="append", required=True, dest="checks")
    review.add_argument("--affected", nargs="+", action="extend", default=[], metavar="NEED",
                        help="Needs whose behavior this change touches besides its linked needs; "
                             "other current needs are recorded as assessed and unaffected")
    review.add_argument("--verdict", choices=("pass", "blocked"), default="pass")
    review.add_argument("--handoff", help="JSON file (or - for stdin) with a handoff array; required for passing review")
    export = commands.add_parser("factory-handoff", help="Export a fresh review of a committed candidate as JSON")
    export.add_argument("change")
    close = commands.add_parser("close", help="Close reviewed changes with human, delegated, or factory acceptance")
    close.add_argument("changes", nargs="+")
    close.add_argument("--by", choices=("human", "fast-forward", "factory"), required=True)
    close.add_argument("--decision", type=Path, help="Factory acceptance JSON from the authorized caller")
    clean = commands.add_parser("clean", help="Dispose closed changes and tasks after preserving useful knowledge")
    clean.add_argument("changes", nargs="+")
    clean.add_argument("--dry-run", action="store_true", help="Validate disposal and preview retained destinations")
    clean.add_argument("--json", action="store_true")
    return cli


def add_memory_parser(commands):
    parent = commands.add_parser("memory", help="Opt in to a memory provider, note lessons, give feedback, forget")
    sub = parent.add_subparsers(dest="memory_command", required=True)
    enable = sub.add_parser("enable", help="Opt this project in; the provider command is mapped per user")
    enable.add_argument("--provider", help="Provider name (default: the current one, else owm)")
    enable.add_argument("--scope", choices=memory.SCOPES, help="Default: the current scope, else local")
    enable.add_argument("--budget", type=int, help="Recall token budget (default: the current one, else 4000)")
    sub.add_parser("disable", help="Turn memory off and keep its settings and data, to enable again later")
    remove = sub.add_parser("remove", help="Erase this project's memory and remove its settings")
    remove.add_argument("--yes", action="store_true", help="Confirm erasing the provider's data")
    remove.add_argument("--keep-data", action="store_true",
                        help="Remove the settings only; the provider keeps the data under the old project ID")
    note = sub.add_parser("note", help="Record an observation an outcome event cannot capture")
    note.add_argument("--kind", choices=memory.KINDS, required=True)
    note.add_argument("--about", action="append", default=[], metavar="PATH", help="Anchor path; repeatable")
    note.add_argument("--need", action="append", default=[], dest="needs", help="Anchor need; repeatable")
    note.add_argument("--change", help="The change it came from")
    note.add_argument("--refers", metavar="ID", help="With --kind round-lesson: the earlier lesson this one judges")
    note.add_argument("--outcome", choices=("kept", "reverted"), help="With --refers: the trial result")
    note.add_argument("text", help=f"At most {memory.MAX_TEXT} characters; no secrets")
    feedback = sub.add_parser("feedback", help="Rate a recalled item")
    feedback.add_argument("item")
    feedback.add_argument("verdict", choices=memory.VERDICTS)
    feedback.add_argument("--reason", default="")
    feedback.add_argument("--into", metavar="ID", help="With merged: the newer item that now says it")
    forget = sub.add_parser("forget", help="Delete memory for good")
    forget.add_argument("ids", nargs="*")
    forget.add_argument("--about", metavar="PATH")
    forget.add_argument("--change")
    forget.add_argument("--all", action="store_true")
    forget.add_argument("--yes", action="store_true", help="Confirm --all")
    proposals = sub.add_parser("proposals", help="Lessons that recur across changes, ready to promote")
    proposals.add_argument("--json", action="store_true")
    resolve = sub.add_parser("resolve", help="Record a proposal's promotion or rejection")
    resolve.add_argument("proposal")
    outcome = resolve.add_mutually_exclusive_group(required=True)
    outcome.add_argument("--promoted-to", metavar="PATH", help="The file that now holds the lesson")
    outcome.add_argument("--rejected", action="store_true")
    export = sub.add_parser("export", help="Export the provider's memory for this project")
    export.add_argument("--out", type=Path)
    status = sub.add_parser("status", help="Show the provider, its declarations and the outbox")
    status.add_argument("--json", action="store_true")


def memory_command(root, args):
    config = project_config(root)
    command = args.memory_command
    if command == "enable":
        settings = memory.enable(root, config, args.provider, args.scope, args.budget)
        print(f"Memory on: provider {settings['provider']}, scope {settings['scope']}, project {settings['project']}.")
        name = settings["provider"]
        found = memory.provider_command(name, root)
        if found:
            print(f"Provider command: {shlex.join(found)}.")
        elif name == memory.REFERENCE_PROVIDER:
            print(f"owm is not installed; {memory.INSTALL_HINT} (then, optionally, 'owm model fetch' "
                  "for semantic recall), or map 'owm' to a command in "
                  "$XDG_CONFIG_HOME/openwish/memory.json or OW_MEMORY_COMMAND.")
        else:
            print(f"Map '{name}' to a command in $XDG_CONFIG_HOME/openwish/memory.json "
                  f'({{"providers": {{"{name}": "COMMAND"}}}}) or set OW_MEMORY_COMMAND.')
        return 0
    if command == "disable":
        settings = memory.disable(root, config)
        print(f"Memory disabled; project {settings['project']} and its settings are kept. "
              "'ow memory enable' turns it back on; 'ow memory remove --yes' erases it.")
        return 0
    if command == "remove":
        return remove_memory(root, config, args)
    if not memory.settings(config):
        raise WishError(memory.off_message(config))
    provider = memory.Memory(root, config)
    project = load_project(root)
    if command in ("note", "feedback", "resolve"):
        if command == "note":
            text = args.text.strip()
            if not text or len(text) > memory.MAX_TEXT:
                raise WishError(f"A note needs 1 to {memory.MAX_TEXT} characters.")
            if args.kind == "preference" and provider.settings.get("scope") == "team":
                raise WishError("Preference notes stay in local scope.")
            if (args.refers is None) != (args.outcome is None) or (args.refers and args.kind != "round-lesson"):
                raise WishError("--refers and --outcome go together, on a round-lesson note.")
            if args.refers and not memory.ITEM_ID.fullmatch(args.refers):
                raise WishError("--refers needs a recalled item ID.")
            for relative in args.about:
                if not contained(root, relative).exists():
                    raise WishError(f"--about path does not exist: {relative}")
            unknown = [n for n in args.needs if n not in project["needs"]]
            if unknown or (args.change and args.change not in project["changes"]):
                raise WishError("Unknown need or change: " + ", ".join(unknown + [args.change or ""]).strip(", "))
            needs = sorted(set(args.needs) | set(project["changes"][args.change]["meta"]["needs"]
                                                 if args.change else ()))
            subject = {"needs": needs, **({"change": args.change} if args.change else {})}
            data = {"kind": args.kind, "text": text, "about": sorted(set(args.about)),
                    **({"refers": args.refers, "outcome": args.outcome} if args.refers else {})}
            event = ("observation", subject, data)
        elif command == "feedback":
            if not memory.ITEM_ID.fullmatch(args.item) or len(args.reason) > memory.MAX_TEXT:
                raise WishError("Feedback needs a recalled item ID and a reason of at most 1000 characters.")
            if (args.verdict == "merged") != bool(args.into) or (args.into and not memory.ITEM_ID.fullmatch(args.into)):
                raise WishError("merged goes together with --into ID, the item that now says it.")
            event = ("feedback", {}, {"item": args.item, "verdict": args.verdict, "reason": args.reason,
                                      **({"into": args.into} if args.into else {})})
        else:
            destination = args.promoted_to
            if destination is not None:
                repository_file(root, destination)
            event = ("resolution", {}, {"proposal": args.proposal,
                                        "outcome": "rejected" if args.rejected else "promoted",
                                        **({"destination": destination} if destination else {})})
        provider.sync(project)
        queued, delivered = provider.submit(*event)
        if queued["id"] in provider.refused:
            raise WishError(f"The provider refused the {command}: {provider.refused[queued['id']][:200]}")
        item = provider.items.get(queued["id"])
        print(f"Recorded {command}" + (f" {item}" if item else "")
              + ("." if delivered else "; queued until the provider is reachable."))
        return 0
    try:
        if command == "forget":
            if not (args.ids or args.about or args.change or args.all):
                raise WishError("Name item IDs, --about PATH, --change C or --all.")
            if args.all and not args.yes:
                raise WishError("--all erases this project's memory for good; confirm with --yes.")
            request = {"all": True} if args.all else {k: v for k, v in (("ids", args.ids), ("about", args.about),
                                                                         ("change", args.change)) if v}
            result = provider.forget(request)
            forgotten = result.get("forgotten") or []
            print(f"Forgot {len(forgotten)} items; erasure {result.get('erasure', 'unknown')}.")
        elif command == "proposals":
            result = provider.call("proposals", {})
            rows = result.get("proposals") or []
            if args.json:
                print(json.dumps(rows, indent=2, ensure_ascii=False))
            for row in rows if not args.json else []:
                print(f"{row.get('id')} → {row.get('home')} (confidence {row.get('confidence')}; "
                      f"evidence {', '.join(map(str, row.get('evidence', [])))})\n  {row.get('statement')}")
            if not rows and not args.json:
                print("No lesson proposals.")
        elif command == "export":
            result = provider.call("export", {})
            text = json.dumps(result, indent=2, ensure_ascii=False)
            if args.out:
                args.out.write_text(text + "\n", encoding="utf-8")
                print(f"Exported to {args.out}")
            else:
                print(text)
        else:
            info = provider.handshake()
            status = provider.call("status", {})
            data = {"provider": provider.settings["provider"], "command": provider.command,
                    "scope": provider.settings.get("scope", "local"), "handshake": info, "status": status,
                    "outbox": len(provider.pending())}
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False))
            else:
                print(f"Provider {info.get('provider')} {info.get('version')} (contract {info.get('contract')}); "
                      f"model calls: {'yes' if info.get('model_calls') else 'no'}; "
                      f"data leaves this machine: {'yes' if info.get('data_leaves_machine') else 'no'}")
                items = status.get("items") or {}
                print("Items: " + ", ".join(f"{v} {k}" for k, v in items.items()) if items else "Items: none")
                print(f"Erasure: {status.get('erasure', 'unknown')}; outbox: {data['outbox']} events waiting")
    except memory.Unavailable as error:
        raise WishError(f"Memory provider: {error}") from error
    return 0


def remove_memory(root, config, args):
    """Erase the provider's data for this project, then drop the settings and local outbox."""
    current = config.get("memory")
    if not isinstance(current, dict):
        raise WishError("Memory is not set up for this project.")
    if args.keep_data:
        memory.remove(root, config)
        print(f"Memory removed; the provider keeps project {current.get('project')}'s data. "
              "Enabling again starts a new, empty memory.")
        return 0
    if not args.yes:
        raise WishError("remove erases this project's memory for good; confirm with --yes "
                        "(or keep the data with --keep-data).")
    provider = memory.Memory(root, {**config, "memory": {**current, "enabled": True}})
    try:
        result = provider.call("forget", {"all": True})
    except memory.Unavailable as error:
        raise WishError(f"Memory provider: {error}. Nothing was changed; retry when the provider is "
                        "reachable, or remove the settings only with --keep-data.") from error
    memory.remove(root, config)
    print(f"Memory removed: forgot {len(result.get('forgotten') or [])} items; "
          f"erasure {result.get('erasure', 'unknown')}.")
    return 0


def recall_memory(project, args, retrieve, files=()):
    """Recalled memory for context, or None with a warning; never fails the command."""
    if not memory.settings(project["config"]):
        print(f"ow: memory: {memory.off_message(project['config'])[:-1].lower()}", file=sys.stderr)
        return None
    provider = memory.Memory(project["root"], project["config"])
    query = args.recall if args.command == "context" else args.query
    surface = getattr(args, "pack", None) or f"{args.command}-{'json' if args.json else 'text'}"
    try:
        return provider.recall(project, retrieve, selection=args.selection, intent=args.intent, query=query or "",
                               files=files, snapshot=repository_snapshot(project["root"]), surface=surface)
    except (memory.Unavailable, OSError, UnicodeError) as error:
        provider.warn(f"{error}; showing context without memory")
        return None


def note_checkout(project):
    """Record this checkout's needs and statuses before it changes any, so a new worktree's
    first eventful command reports only what that command changed."""
    provider = memory.Memory(project["root"], project["config"])
    try:
        provider.sync(project)
    except Exception as error:  # noqa: BLE001 - memory is optional and must never break the command
        provider.warn(f"checkout state not recorded: {error}")


def record_memory(root, args, result):
    """Queue this command's events and deliver them; memory never fails an OW command."""
    try:
        config = project_config(root)
    except WishError:
        return
    if not memory.settings(config):
        return
    provider = memory.Memory(root, config)
    try:
        provider.record(load_project(root), args.command, args, result)
        provider.flush()
    except Exception as error:  # noqa: BLE001 - memory is optional and must never break the command
        provider.warn(f"events not recorded: {error}")


def checked_project(root, *, code=False):
    project = load_project(root)
    errors = validate(project)
    if not errors:
        budget_errors, _ = check_budgets(project, code=code)
        errors.extend(budget_errors)
    if errors:
        raise WishError("Project needs attention:\n- " + "\n- ".join(errors))
    return project


def change_line(change):
    after = f"; after {', '.join(change['after'])}" if change.get("after") else ""
    return (f"{change['id']} [{change['status']}] {change['title']} — "
            f"{change['done']}/{change['tasks']} tasks; review: {change['review']}{after}")


def readiness_lines(ready, waiting, unplanned):
    lines = []
    for default, tasks in (("READY", ready), ("WAIT", waiting)):
        for task in tasks:
            label = "ASK" if task.get("ask") else default
            needs = "; ".join(f"{need['id']} — {need['outcome']}" for need in task.get("needs", []))
            kind = " [investigate]" if task.get("kind") == "investigate" else ""
            lines.append(f"{label} {task['id']}{kind} {task['title']}" + (f" — {needs}" if needs else ""))
            if task.get("blocker"):
                lines.append(f"  {task['blocker']}")
    plannable = [change for change in unplanned if not change["waiting_on"]]
    for change in plannable:
        lines.append(f"PLAN {change['id']} {change['title']} — {', '.join(change['needs'])}")
    if plannable:
        lines.append("  Unplanned: verify prerequisites in the repository, then plan (ow-plan); "
                     "review a verification-only change directly.")
    later = [change for change in unplanned if change["waiting_on"]]
    if later:
        lines.append(f"LATER {len(later)} unplanned changes wait for predecessors: "
                     + ", ".join(change["id"] for change in later))
    asks = sum(bool(task.get("ask")) for task in waiting)
    flight = asks + sum(task.get("kind") == "investigate" and task.get("status") == "in-progress" for task in ready)
    if flight:
        lines.append(f"Investigations in flight: {flight}, {asks} awaiting a human. Keep two or three; "
                     "send ASK questions as one batch (ow-plan).")
    return lines


def print_installation(report):
    print("Harnesses: " + ", ".join(report["harnesses"]))
    counts = (f"{report[key]} {key.replace('_', ' ')}" for key in
              ("installed", "upgraded", "downgraded", "unchanged", "kept_newer") if report[key])
    print("Integration files: " + ", ".join(counts))


def handoff_input(source):
    if source is None:
        return None
    if source == "-":
        try:
            value = json.load(sys.stdin)
        except json.JSONDecodeError as error:
            raise WishError(f"Cannot read handoff JSON from stdin: {error}") from error
        if not isinstance(value, dict):
            raise WishError("Expected a JSON object with a handoff array on stdin")
    else:
        value = read_json(Path(source))
    return value.get("handoff")


def run(args):
    if args.command == "init":
        root = (args.root or args.path).resolve()
        if (root / "openwish/config.json").exists():
            project_config(root, migratable=True)
        harnesses = args.harness or select_harnesses(installed_harnesses(root))
        report = initialize(root, harnesses, confirm_downgrade=confirm_downgrade)
        print(f"{'Initialized' if report['initialized'] else 'Checked'} OpenWish in {root}")
        print_installation(report)
        if report["migration"]:
            print(f"Migrated OW schema {report['migration']['from']} to {SCHEMA_VERSION}.")
            for note in report["migration"]["notes"]:
                print(f"- {note}")
        if report["initialized"]:
            print("Start with ow-onboard or ow-propose in your agent.")
        return 0
    root = project_root(args.root)
    if args.command != "skills":  # installing handles newer files through its downgrade prompt
        require_current_cli(root)
    project_config(root)
    if args.command == "skills":
        print_installation(install_skills(root, args.harness, confirm_downgrade=confirm_downgrade))
        return 0
    if args.command == "memory":
        return memory_command(root, args)
    if args.command == "new":
        print(new_artifact(root, args.kind, args.id, args.title, needs=args.needs,
                           fast_forward=args.fast_forward, after=args.after))
        record_memory(root, args, None)
        return 0
    if args.command == "section":
        print(read_sections(root, args.targets))
        return 0
    if args.command == "run-check":
        code, text = run_check(root, args.name, args.evidence, args.argv, args.attempts)
        print(text)
        record_memory(root, args, (code, text))
        return code
    if args.command == "check":
        project = load_project(root)
        errors, warnings = validate(project), []
        if not errors:
            errors, warnings = check_budgets(project, code=not args.artifacts_only)
            if not args.artifacts_only and not errors:
                files = project_files(root)
                warnings.extend(reference_warnings(project, mentions(project, files)))
                warnings.extend(knowledge_warnings(project, files))
        if args.json:
            print(json.dumps({"errors": errors, "warnings": warnings}, indent=2))
        else:
            for level, messages in (("ERROR", errors), ("WARN", warnings)):
                for message in messages:
                    print(f"{level} {message}")
            print(f"{'FAIL' if errors else 'PASS'} (structure and budgets): "
                  f"{len(errors)} errors, {len(warnings)} warnings")
        return 1 if errors else 0
    if args.command == "outdated":
        data = outdated_data(load_project(root), args.since, args.files)
        print(json.dumps(data, indent=2, ensure_ascii=False) if args.json else outdated_text(data))
        return 0
    project = checked_project(root, code=args.command in ("close", "factory-handoff") or
                              (args.command == "record-review" and args.verdict == "pass"))
    if args.command == "status":
        data = status_data(project)
        if args.json:
            print(json.dumps(data, indent=2))
        else:
            print(f"{data['product']} — {len(data['needs'])} needs; ~{data['needs_tokens_estimate']} context tokens")
            for need in data["needs"]:
                unresolved = f"; {len(need['open'])} open" if need.get("open") else ""
                print(f"{need['id']} [{need['currency']}] {need['title']} — active changes: "
                      + (", ".join(need["changes"]) or "none") + unresolved)
            for change in data["changes"]:
                print(change_line(change))
            for label, keys in data["retention"].items():
                if keys:
                    print(f"{label.replace('_', ' ').capitalize()}: {', '.join(keys)}")
            for warning in data["repository_warnings"]:
                print("WARN " + warning)
        if memory.settings(project["config"]):
            provider = memory.Memory(root, project["config"])
            try:
                count = len(provider.call("proposals", {}).get("proposals") or [])
                if count:
                    print(f"Memory: {count} lesson proposals pending (ow memory proposals)", file=sys.stderr
                          if args.json else sys.stdout)
            except memory.Unavailable as error:
                provider.warn(f"{error}; proposals omitted")
    elif args.command == "graph":
        graph = need_graph(project, args.selection)
        if args.json:
            print(json.dumps(graph, indent=2, ensure_ascii=False))
        else:
            for need in graph["needs"]:
                print(f"{need['id']} [{need['currency']}] {need['title']}")
            for edge in graph["relations"]:
                print(f"{edge['source']} {edge['kind']} {edge['target']}: {edge['reason']}")
            print("Recorded intent links guide investigation; all current needs remain binding.")
    elif args.command == "context":
        data = context_data(project, args.selection, linked=args.linked)
        recalled = recall_memory(project, args, data["retrieve"]) if args.recall is not None else None
        if args.recall is None and memory.settings(project["config"]):
            note_checkout(project)
        if args.json:
            if recalled is not None:
                data["memory"] = recalled.data
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(data.pop("needs"))
            work = data.pop("work")
            lines = [change_line(change) for change in work["changes"]]
            lines += readiness_lines(work["ready"], work["waiting"], work["unplanned"])
            lines += ["WARN " + warning for warning in work["warnings"]]
            print("\n# Work (readiness is not permission)\n" + ("\n".join(lines) or "No changes."))
            presets = data.pop("presets")
            if presets:
                print("\n# Presets (read each; it replaces the OW defaults it names)\n" + "\n".join(
                    f"{row['name']}: {row['path']} replaces {', '.join(row['overrides'])}" for row in presets))
            if recalled is not None and recalled.text:
                print("\n" + recalled.text)
            elif args.recall is None and memory.settings(project["config"]):
                print("\n# Memory is on: add --recall and the step's --intent to recall lessons")
            print("\n# Retrieval manifest and estimated size\n" + json.dumps(data, indent=2, ensure_ascii=False))
    elif args.command == "recall":
        retrieve = context_data(project, args.selection)["retrieve"]
        recalled = recall_memory(project, args, retrieve, files=args.files)
        if recalled is None:
            return 3
        if args.json:
            print(json.dumps({**recalled.data, "retrieve": retrieve}, indent=2, ensure_ascii=False))
        elif recalled.text:
            print(recalled.text)
    elif args.command == "ready":
        ready, waiting = ready_tasks(project, args.selection)
        unplanned = unplanned_changes(project, args.selection)
        if args.json:
            print(json.dumps({"ready": ready, "waiting": waiting, "unplanned": unplanned}, indent=2))
        else:
            for line in readiness_lines(ready, waiting, unplanned):
                print(line)
            if not ready:
                print("No agent-ready tasks. Inspect change scope and evidence before planning work or reviewing results.")
    elif args.command == "task":
        set_task(project, args.task, args.status, args.evidence)
        print(f"{args.task}: {args.status}")
        record_memory(root, args, None)
    elif args.command == "trace":
        data = trace_data(project, project_files(root), args.selection)
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            for need in data["needs"]:
                print(f"{need['id']} [{need['currency']}] {need['title']}")
                print("  checks: " + (", ".join(need["checks"]) or "none traced"))
                if need["files"]:
                    print("  other: " + ", ".join(need["files"]))
            for warning in data["warnings"]:
                print("WARN " + warning)
            print(data["note"])
    elif args.command == "summary":
        print(summary(project, args.selection))
    elif args.command == "mode":
        set_mode(project, args.change, args.mode)
        print(f"Mode {args.mode}: {args.change}")
        record_memory(root, args, None)
    elif args.command == "record-review":
        record = record_review(project, args.change, args.summary, args.checks, args.affected, args.verdict,
                               handoff=handoff_input(args.handoff))
        print(f"Recorded {args.verdict} review for {args.change}. Affected: {', '.join(record['affected'])}; "
              f"assessed unaffected: {', '.join(record['unaffected']) or 'none'}")
        record_memory(root, args, record)
    elif args.command == "factory-handoff":
        print(json.dumps(factory_handoff(project, args.change), indent=2, ensure_ascii=False))
    elif args.command == "close":
        decision = read_json(args.decision) if args.decision is not None else None
        for warning in close_changes(project, args.changes, args.by, decision=decision):
            print("WARN " + warning)
        print("Closed " + ", ".join(args.changes) + "; current needs remain binding.")
        record_memory(root, args, None)
    elif args.command == "clean":
        report = clean_changes(project, args.changes, dry_run=args.dry_run)
        if args.json or args.dry_run:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            for warning in report["warnings"]:
                print("WARN " + warning)
            for key, removed in report["successors"].items():
                print(f"{key}: no longer waits for {', '.join(removed)}")
            print("Disposed " + ", ".join(report["changes"]) + "; needs, code, and tests retained.")
        if not args.dry_run:
            record_memory(root, args, report)
    return 0


READ_ONLY = {"context", "recall"}   # commands that write no project file


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command in READ_ONLY:
            with cached_snapshots():
                return run(args)
        return run(args)
    except (KeyboardInterrupt, EOFError):
        print("\now: Cancelled.", file=sys.stderr)
        return 130
    except (WishError, OSError) as error:
        if args.command == "check" and args.json:
            print(json.dumps({"errors": [str(error)], "warnings": []}, indent=2))
        else:
            print(f"ow: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
