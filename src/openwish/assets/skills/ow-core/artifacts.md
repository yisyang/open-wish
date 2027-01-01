# OW artifact reference — schema 9

Formats and commands. Workflow guidance lives in the skills, starting with `ow-core`;
project rules live in `openwish/policy.md`. Everything under `openwish/` is the
project's: OW writes there only through its commands and schema migrations.
Markdown files use TOML frontmatter between `+++` lines.

```text
openwish/
  config.json                 # schema 9, product name, size targets, optional memory opt-in
  installation.json           # installer bookkeeping
  policy.md                   # project policy, adding to or overriding ow-core
  needs/N-001.md              # durable intent
  changes/C-001/change.md     # disposable purpose, scope, approach, verification
  changes/C-001/tasks.json    # disposable task list
  changes/C-001/review.json   # latest review, written by ow record-review
```

## Needs

`ow new need N-001 --title "Monthly reconciliation"`, then fill in:

```toml
+++
id = "N-001"
title = "Monthly reconciliation"
currency = "current"
actor = "Operations staff"
outcome = "Reconcile monthly transactions without copying records."
acceptance = ["Representative reconciliation completes without retyping rows."]
open = ["Should voided transactions appear in the export?"]
confirmed_at = ""
+++

Genuine constraints and essential rationale go in the body.
```

- `currency` is `current` or `retired`. All current need content, including relation
  reasons, enters `ow context` and review freshness, except that `open` enters only
  `ow context`, marked not binding.
- `confirmed_at` is empty for inferred intent and an ISO date after a human actually
  confirms every acceptance criterion.
- Optional `open`: undecided questions, one sentence each; `ow status` counts them.
- Optional `references = ["docs/rules.md", "data/catalog.json"]` name existing,
  non-ignored repository files holding detailed rules or data. No symlinks, `..`
  or paths inside `openwish/changes/`. `ow context` lists and sizes them; it does
  not include their content.
- Optional `relations` sit on the source need, one inline table per line:

  ```toml
  relations = [
    {kind = "constrains", need = "N-001", reason = "Raw records must stay on-device."},
  ]
  ```

  `kind` is `requires` or `constrains` (meanings in `ow-propose`). Each table has
  exactly `kind`, `need` and a nonempty `reason`. Targets must exist; no self-links
  or duplicate kind/target pairs; current needs may only target current needs.
  Cycles are allowed.

## Changes

```sh
ow new change C-001 --title "Local transaction export" --need N-001 --need N-002
ow new change C-002 --title "Scheduled exports" --need N-001 --after C-001
```

```toml
+++
id = "C-001"
title = "Local transaction export"
needs = ["N-001", "N-002"]
status = "open"
mode = "default"
+++
```

The body's template headings (Purpose, Scope, Approach, Verification, Handoff) are
guidance, not a required schema. Scope states **delivers now**, **preserves**,
**defers** (each with its destination) and **prerequisites** (each with its provider); Verification states **exit evidence**.

- `status`: `open | in-progress | review | closed`. `ow task` moves an open or
  reviewed change to `in-progress`; `record-review` sets `review` (pass) or
  `in-progress` (blocked); `close` sets `closed`, `closed_by` and `closed_at`.
  Factory closure adds `factory_acceptance`.
- `mode`: `default | fast-forward`. Changing mode makes a pending review stale.
- Optional `after = ["C-001"]`: predecessors (existing, acyclic). The change and its
  tasks wait while any predecessor is below the gate: `review` or `closed` status,
  or only `closed` when `successors_wait_for = "acceptance"`. `close` requires
  predecessors closed first or in the same batch; `clean` removes disposed IDs from
  successors; review freshness ignores `after`.
- Use a fresh ID for follow-up work.

## Tasks

`changes/C-001/tasks.json`:

```json
{"tasks": [{
  "id": "C-001/T-001", "title": "Export the selected month's transactions",
  "status": "open", "acceptance": "Export contains exactly the selected month's records.",
  "depends_on": [], "kind": "agent", "files": ["src/transactions/export.py"], "evidence": ""
}]}
```

Required: `id` (qualified by its change), `title`, `status`, `acceptance`. Optional
with defaults: `depends_on = []`, `kind = "agent"`, `files = []`, `evidence = ""`.
Status is `open | in-progress | blocked | done`; `done` requires evidence and
finished prerequisites. Dependencies stay within the change and form an acyclic
graph; list order is the scheduling preference.

`kind` is `agent`, `manual` (an observation only a human can make) or `investigate`
(findings and a decision or proposal, never delivered behavior). Investigations
ignore the change's `after` gate; starting one leaves an `open` change open, and
delivery tasks may depend on it. `ow ready` lists a blocked investigation as `ASK`
(`"ask": true` in JSON) and counts investigations in flight.

An empty list is valid for verification-only work or a future candidate not yet
planned. `ow ready` lists active changes without delivery (`agent` or `manual`)
tasks as `unplanned` in `after` order, with what each is `waiting_on` (`PLAN` when
nothing, `LATER` otherwise), and marks ready investigations `[investigate]`.

```sh
ow task C-001/T-001 in-progress
ow task C-001/T-001 done --evidence "tests/test_export.py: 4 passed; two-month fixture exact"
```

## Review, closure and disposal

```sh
ow record-review C-001 --summary "Monthly reconciliation no longer needs row copying" \
  --check "python -m unittest tests.test_export: 6 passed in 0.4s" \
  --affected N-003 --handoff /tmp/ow-handoff.json      # or --handoff - to read stdin
ow summary C-001
ow close C-001 --by human                              # after actual human acceptance
ow clean C-001 --dry-run
ow clean C-001
```

- `--affected` names needs whose behavior the change touches beyond its linked needs
  (which are always affected). Every other current need is recorded as **assessed
  and unaffected**; the reviewer must actually make that judgment.
- `--verdict blocked` records unresolved findings. A passing review needs all tasks
  done, at least one check, and a handoff with no `unresolved` items.
- The handoff input is temporary JSON outside the repository. It is copied into
  `review.json`:

  ```json
  {"handoff": [{
    "requirement": "Export exactly the selected month without uploading raw records",
    "disposition": "implemented",
    "destinations": ["src/transactions/export.py", "tests/test_export.py"],
    "evidence": "Independent two-month fixture and local-only boundary check pass."
  }]}
  ```

  Each item has exactly these four fields. `disposition` is `implemented`,
  `retained`, `deferred`, `superseded` or `unresolved` (meanings in Safe to forget,
  `ow-review`). Destinations are existing, non-ignored, repository-relative files;
  only `unresolved` may have none, `implemented` cannot cite `openwish/` records,
  and only `deferred` may cite another active change.

**Freshness.** A passing review records digests of its inputs: the change (except
status, closure fields and `after`), its tasks, every current and linked need (except
`open`), the handoff and its destinations, config (except `memory`), project policy, and checked-out
submodule revisions. Product files outside `openwish/` (tracked and unignored,
including submodules) are recorded as one digest and, in a Git repository, the tree
ID of their content. Any difference makes the review stale; `ow summary` and
`ow close` name the changed paths. Committing a parent gitlink that pins the
reviewed checkout leaves the review fresh; both commands warn while a pin differs
from its checkout. Missing or conflicted submodule checkouts prevent a fresh
passing review.

**Cleanup.** `ow clean` removes only `change.md`, `tasks.json` and `review.json` of
closed changes, after preflighting the whole batch. It refuses unknown files,
symlinks, missing or ignored handoff destinations, destinations inside the batch,
and retained reviews that cite the batch, and warns about retained files that still
mention a removed change ID. Later code edits do not block cleanup.

## Check records

```sh
ow run-check --name unit --evidence ../evidence/C-001 -- python -m unittest discover -s tests
```

Writes the command's output to `unit.log` and a record to `unit.json` in the evidence
directory, and prints a summary line, plus the log's last 30 lines on failure. `status` is `PASS`, `FAIL` or `FLAKY` (failed, then passed
within `--attempts`; exit 4). A record still `RUNNING` whose `pid` is gone was
killed. A second run under one name writes `unit-2`. The evidence directory is
outside the repository or ignored by it, because logs inside it would make pending
reviews stale. Cite the summary line as a task's `--evidence` or a review's `--check`.

## Memory

```sh
ow memory enable [--provider owm] [--scope local|team] [--budget 4000]
ow memory disable | remove --yes | remove --keep-data
ow context C-001 --linked --recall ["QUERY"] --intent implement
ow recall [IDS] [--query Q] [--file PATH]... [--intent I] [--json]
ow memory note --kind KIND [--about PATH]... [--need N] [--change C] "TEXT"
ow memory feedback ITEM helpful|misleading|wrong [--reason "..."] | ITEM merged --into NEWER
ow memory proposals | resolve P --promoted-to PATH | resolve P --rejected
ow memory forget ITEM... | --about PATH | --change C | --all --yes
ow memory status | export [--out FILE]
```

`memory` in `config.json` holds `provider` (a name; each user maps it to a command in
`$XDG_CONFIG_HOME/openwish/memory.json` or `OW_MEMORY_COMMAND`; `owm` is also found on
`PATH` after `uv tool install ow-memory-manager`), `contract`, a stable
`project` ID, `recall_token_budget`, `scope` and `enabled` (`disable` keeps the
settings; `remove --yes` erases the memory, then the settings). OW sends outcome events itself, from
outside the repository, and never fails a command over memory. Recall follows the
needs, within the budget, and never removes anything. Note kinds: `pitfall`,
`tool-quirk`, `context-hint`, `plan-miss`, `round-lesson`, `preference` (local scope
only); at most 1,000 characters.

## Inspection

```sh
ow status --json            # needs, changes, task progress, review state, retention groups
ow context [IDS] [--json]   # all current needs, work state and warnings, and a sized retrieval manifest
ow context C-001 --linked   # linked and related needs in full, the rest by title and outcome
ow section PATH[#anchor]... # a Markdown doc's outline with sizes, or the named sections
ow graph [N-001] [--json]   # recorded need relations and their endpoints
ow trace [N-001] [--json]   # need → files and tests that mention the need ID
ow outdated --since REV [PATH]... [--json]   # notes and guide passages the change since REV may have made untrue
ow ready [IDS] [--json]     # ready tasks, blockers and unplanned changes
ow summary IDS              # need → outcome → evidence, freshness and why a review is stale
ow check [--json] [--artifacts-only]
```

`--root PATH` goes before the subcommand; otherwise the project root is found from
the current directory upward. Status retention groups: `cleanup_candidates`,
`awaiting_acceptance`, `blocked_changes`, `retired_needs`.

**Trace.** `ow trace` scans code, tests and docs (not `openwish/` or installed
guidance) for need IDs, and lists test locations separately. Missing traces do not
prove a need is unprotected. `ow check` warns about mentions of unknown or retired
needs, needs citing paths Git ignores, and changes linking to another change's
files.

## Configuration and installation

`config.json`: `version: 9`, `product`, `needs_token_budget` (default 24000, a soft
target that warns at 80%), `source_hard_limit` (default 0 = off),
`successors_wait_for` (`review`, the default, or `acceptance`), `factory_closure`
(default `false`), `presets` (Presets
and overrides in `ow-core`), `memory` (Memory, above), and
`code_exceptions` (each with exact `path`, `kind` of `data`, `low-complexity` or
`generated`, and `reason`). OW artifacts warn at 8,000 estimated tokens (UTF-8
bytes/3); a change's working design (its files other than `tasks.json` and
`review.json`) warns at 3,000; source warns at 500 nonblank lines. Excepted files still warn with their
reason, except `generated` ones (tool output such as lockfile loaders or vendored
releases), which are silent; every exception warns once its file is gone. Only a configured `source_hard_limit` makes size an error.

`ow init` offers a harness multi-select, or use `ow init --harness opencode claude`.
Reinitializing keeps project knowledge and policy, upgrades older skills and asks
before downgrades; `ow skills --harness NAME` uses the same installer.

`ow init` migrates older schemas to the current one, keeping project text and reviews; other
commands on an older schema ask for it.
