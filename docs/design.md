# OpenWish framework design — 0.8

## Core invariant

Every solution is evaluated against all current needs, including delivered outcomes.
Needs preserve durable intent; code expresses implemented behavior; tests check it;
working design and coordination are disposable.

```text
Needs ← referenced by → Changes → contain Tasks
```

Need/change references are many-to-many. Task dependencies are local to a change,
so deleting a change cannot break another change's plan.

## Repository architecture

Python 3.11+ and the standard library. Markdown with TOML frontmatter holds needs and
changes; JSON holds tasks, reviews, configuration and installer bookkeeping.

Each module in `src/openwish/` opens with a one-line responsibility docstring; read
those rather than a duplicated table here. Dependency direction:

```text
cli ─→ views ─→ workflow ─→ handoff, trace, repository ─→ storage
   └─→ scaffold, integrations, context, sections, checks, budgets, validation ─→ model ─→ storage
       integrations, context, validation ─→ presets ─→ storage
```

`model.py` holds pure projections and scheduling; filesystem effects stay in
`storage.py`, `repository.py` and the command modules. There is no class hierarchy
or persistent derived model; every command reads current files.

## Needs

`needs/N-001.md` holds title, actor, outcome, acceptance, optional `open` (undecided
questions and proposed criteria, never binding), currency, `confirmed_at`, an
optional body, optional `references` (existing, non-ignored repository files; no
symlinks, `..` or change paths) and optional `relations` (`requires | constrains`
inline tables with a reason). Validation rejects missing targets, self-links,
duplicates, empty reasons and current-to-retired links; semantic cycles are valid.
`ow graph` derives incident edges in one pass, without transitive inference.

## Changes and tasks

`changes/C-001/change.md` has `needs`, `status` (`open | in-progress | review | closed`),
`mode` (`default | fast-forward`), optional `after` (predecessor changes, acyclic) and a
prose body whose headings are conventions. `after` is the only cross-change link and
is scheduling only: `model.waiting_on` applies the configured gate (`review` or
`acceptance`), `close` refuses to accept a change before its predecessors, review
freshness ignores the field, and `clean` removes disposed IDs from successors so no
reference dangles. Whether prerequisites truly exist remains a code inspection.
`tasks.json` lists tasks with `id`, `title`, `status`, `acceptance` and optional
`depends_on`, `kind` (`agent | manual | investigate`), `files`, `evidence`. `done`
needs evidence; dependencies are local and acyclic. `ow task` updates one task
atomically, checks evidence and prerequisites, and moves a reviewed change, or an
open one starting delivery, to `in-progress`. `ready` reports readiness, never
permission. Investigations are exempt from the `after` gate, because they produce
findings rather than behavior and learning late is the cost sequencing would
otherwise impose; a blocked investigation is a question for a human and is listed
as `ASK`; a change with only investigations is still listed as unplanned,
and whether its prerequisites exist is judged from the code.

## Review and freshness

Each change has one `review.json`, replaced on every review:

- `verdict`, `summary`, `checks`, `handoff`, `at`.
- `affected`: linked needs plus `--affected` additions. `unaffected`: every other
  current need, recorded as assessed. The agent is responsible for that judgment;
  the record makes it explicit and the summary shows it.
- `inputs` (passing reviews): short digests of the change (without lifecycle fields
  or `after`), tasks, each current and linked need (without its non-binding `open`
  items), the handoff and each destination, config, project policy, the product
  files outside `openwish/`, and checked-out submodule revisions. Product files
  are recorded as one digest over their content plus executable bits and, in a
  Git repository, the tree ID of their current content, built in a temporary
  index so uncommitted edits count. The parent's gitlinks are not inputs:
  committing the reviewed pin is routine, so `ow close` and `ow summary` only
  warn while a pin differs from its checkout. Schema-5 reviews, which recorded
  a digest per file, and reviews from before 1.0.0-rc.3, whose component digest
  also covered gitlinks, remain fresh while nothing changes.

Freshness compares recorded and current inputs. Any difference is stale, and the
error lists what changed (approach, tasks, `N-001 modified`, `src/x.py added`, and
so on, from the difference between the recorded and current trees when both
exist), so a reviewer can refresh only the affected verification. Whole-product
digests keep the check conservative: a parallel change's edits also stale a
pending review, deliberately, because the reviewer must judge whether they matter.

Repository discovery uses Git tracked and unignored untracked files (recursively into
submodules, including staged gitlinks and checked-out revisions); non-Git projects
walk the filesystem. Build and dependency directories and symlinks are excluded.
Missing, conflicted or uninspectable components produce warnings and prevent a fresh
passing review or closure. Recording a review, closing a batch, cleaning a batch and
each status/summary projection take one repository snapshot per command and hash
each product file once for it, however many reviews they check.

Passing requires all tasks done, at least one check, and a nonempty handoff with no
`unresolved` items. Handoff items have exactly `requirement`, `disposition`
(`implemented | retained | deferred | superseded | unresolved`), `destinations` and
`evidence`. Destinations are existing, non-ignored repository files; implemented
behavior cannot cite `openwish/` records, and only deferred work can cite another
active change. Validation establishes existence and structure, not meaning.

## Closure and cleanup

`close` preflights every selected change, then records `closed`, `closed_by`
(`human | fast-forward | factory`) and `closed_at`. Fast-forward requires its
explicit mode. Factory closure requires the project's `factory_closure` opt-in and
matches an external decision to a fresh review and committed candidate (`factory.py`). Closure leaves needs alone. `clean`
preflights the batch, then removes only `change.md`,
`tasks.json` and `review.json`; unknown files or symlinks cause refusal. It rejects
missing or ignored destinations, destinations inside the batch, closed deferred
successors and retained reviews that cite the batch, and warns about retained text
files that still mention a removed change ID. Closed reviews are historical; later
code edits do not block cleanup. Multi-file operations are preflighted, not
transactional; each file write is atomic.

## Outdated knowledge

`outdated.py` lists what a change may have made untrue, from the diff since a commit: the
memory notes the provider ties to its files, and the 15 guide paragraphs (docs folders,
entry files and documents a need cites; no dated records) that share the most telling
words with one changed file. Words are compared per file, because in a large change the
words of one file drown in the rest. It calls no model and decides nothing: age, rewrites
and missing files alone are poor signs that a note is wrong.

## Trace

`trace.py` scans code, test and doc files (not `openwish/` or installed guidance) for
need and change IDs. `ow trace` reports, per need, which conventional test locations
and other files mention it, plus current needs with no traced check. `ow check` warns
about mentions of unknown or retired needs. The link is derived from the repository
on demand; nothing is stored, and absence of a trace is never treated as proof.

`validation.knowledge_warnings` adds two `ow check` warnings: a current need citing an
existing path that repository inspection excludes (ignored, so a fresh clone lacks it),
and a change body linking to another change's files. Referenced docs are not scanned,
because explaining how to obtain an ignored input is their job.

## Check records

`checks.py` runs one command, streams its output to a log file and writes a small
JSON record beside it: command, working directory, times, exit code, status and the
repository's HEAD with a dirty flag. A failure followed by a pass within `--attempts`
is `FLAKY` and exits 4. Records live outside the repository or in an ignored
directory, so they are never review inputs and need no schema.

## Context and bounds

`ow context` includes all current need content without truncation (`open` items marked
not binding), plus work state for the selection (changes with review freshness, ready
and waiting tasks, unplanned changes, and repository, budget and knowledge warnings),
so one call starts a session. `--linked` with a selection keeps complete content for
the needs the selection links and the needs sharing a recorded relation with them,
lists every other current need by title and outcome, and limits the manifest's
references to the complete ones. It serves work on one task of a planned change,
whose plan and final review read every need.
`--json` adds review scope and sized retrieval entries (`included: false`) for selected changes, tasks,
linked retired needs and need references. Estimates use UTF-8 bytes/3 and exclude
other source and conversation. `needs_token_budget` (default 24,000) warns at 80%;
OW artifacts warn at 8,000 estimated tokens, except machine-written `review.json` and
`installation.json`, and so do text docs that current needs reference (referenced data
and code are sized as data and source); source warns at 500 nonblank lines and fails only under an opt-in
`source_hard_limit`. Configured exceptions keep warning with their reason, except
`generated` files, which are tool output and stay silent until they disappear. Status derives retention groups for closed, awaiting-acceptance
and blocked changes and retired needs.

`ow section` prints a Markdown doc's heading outline with estimated sizes, or the
sections named by their GitHub-style anchors, so sessions read part of a large doc.

## Memory

`memory.py` is OW's side of the [memory contract](memory-contract.md). The optional
`memory` key in `config.json` names a provider, the contract, a stable project ID, a
recall budget, a scope and `enabled`; `ow memory enable` writes it, `disable` sets
`enabled` to false and keeps the rest, and `remove` erases the provider's data before
deleting it. The review config digest excludes it, so none of these stales a review. The provider name resolves to a
command through `OW_MEMORY_COMMAND` or `$XDG_CONFIG_HOME/openwish/memory.json`, never
through the repository; only the reference name `owm` also falls back to `PATH`,
skipping relative entries and directories inside the project. Each call is one subprocess, `COMMAND ow-memory/1 OPERATION`,
with JSON on stdin and stdout and a per-operation timeout; a handshake per OW command
checks the contract version first.

After each successful eventful command (`new`, `mode`, `task`, `record-review`,
`close`, `clean`, `run-check`), the CLI compares need digests and change statuses
with what this checkout last sent, queues the transitions and then the command's own
events in a per-project outbox under `$XDG_STATE_HOME/openwish/memory/`, and delivers
them in batches. On POSIX a separate delivery lock serializes consumers, including
the enqueue of explicit notes, ratings and resolutions so the caller receives its
own receipt, and the drain and provider call for `forget`. On Windows, shared
outboxes still require one OW process at a time. OW keeps a batch for retry until
the provider accounts for every event.
Worktrees share the outbox under a file lock but keep separate
baselines, so branches never undo each other's transitions; `ow context` records a new
checkout's baseline. `context` and `recall` build one repository snapshot per command. Event IDs derive from content and sequence, so redelivery is idempotent.
Failures warn and leave events queued; `context` continues without memory and
standalone `recall` reports unavailability. `note`, `feedback` and `resolve` go through the same outbox;
`forget` delivers the outbox first and fails loudly, since the user asked for it.

`ow context --recall` and `ow recall` sync and deliver, then send the selection,
intent, query, files, need digests, retrieval manifest and budget. Without a query,
OW sends the selected changes' and open tasks' titles (or the needs' titles), so a
provider can rank lessons by meaning for a bare `--recall`. For a single change,
when explicit `--file` paths match open tasks, only those tasks supply titles,
files and the optional task ID. OW validates the response against the repository
snapshot and current needs, then selects in provider order for the requested
surface. `memory_render.py` fits whole quoted records for worker and ordinary
text. Worker blocks are standalone, with a compact citation and no hint or footer.
Context fits annotations and other optional material after the items, charging
the rendered addition while preserving the needs and every manifest entry.
JSON returns validated metadata under the candidate budget. OW queues the
selection and, for text, its size before printing the same block. Each selected
change gets a `recall.served` event in the invocation's receipt group.

## Agent guidance

Skills are product assets in `src/openwish/assets/skills/`. Each rule has one
owner: `ow-core` holds OW's principles and authority; each other skill holds one procedure
and the shared sections it owns (Right-size intent and delivery in `ow-propose`, the
Architecture rubric in `ow-align`, Task sizing, Plan a candidate, Reconcile the plan and Strategic
verification in `ow-plan`, Safe to forget in `ow-review`). Other skills refer to these
sections by name instead of restating them. Worked examples use domains that do not
appear in the evaluation scenarios.

## Integration and compatibility

Eleven canonical skills are packaged once, with thin adapters for OpenCode, Claude Code,
Codex and generic Agent Skills. OW owns only what it installs as skills; everything
under `openwish/` is the project's, including `policy.md`, which `ow init` writes once
from a short starter. `ow-core` carries OW's policy and the artifact reference, which
documents the CLI and so upgrades with it, and every preset under `presets/`; the
project's `config.json` selects which ones agents read, and `ow context` lists them.
`presets.py` holds the defaults a project may replace and parses the `Overrides:` line
that presets and project policy share; `ow check` rejects unknown presets, two presets
replacing one default, and policy overrides of anything else. `migrations.py` brings older schemas
forward: for schema-4 projects it drops policy blocks and references whose digests
match text OW shipped under schema 4 (`assets/migrations/schema-4.json`) and keeps
and reports everything else. Schema 5, 6 and 7 projects need only the version bump. In
every case it writes the schema version last. The installer offers interactive multi-select and
repeatable flags, deduplicates shared paths, stamps each file with the OW version,
records ownership in `installation.json`, upgrades older files, leaves equal versions
alone, asks before downgrades, preserves unversioned unrecorded files, and preflights
every selected harness before writing. Deselection does not uninstall. Schema 9 is
current; `init`, `skills` and project commands reject other schemas before writing.
When the schema changes, `init` gains a migration from each earlier schema, run after
a whole-project preflight, and project commands on an older schema direct users to it.

## Verification

Deterministic tests cover need links, task readiness and updates, manual blockers,
cycles, malformed artifacts, complete context, review freshness and its explanations,
need assessment records, handoff validation, trace, safe cleanup, provenance,
submodules, schema refusal, the installer and terminal handling. CLI scenarios run
default and fast-forward lifecycles in temporary projects. Distribution checks install
built wheels and sdists and exercise both aliases and a lifecycle.

Skill behavior is evaluated separately (`evals/`): a runner executes scenarios per arm
(OW skills versus no-OW baseline), runs multi-stage scenarios as fresh sessions, grades
executable scenarios with external acceptance checks and with seeded mutants against
the product's retained tests, and records time and token usage. Dry-run scenarios can
be graded by a fresh agent session against their assertions (`grade --judge`). A unit
test keeps the evaluator references and acceptance checks consistent. Small samples do
not prove behavior across every model or harness.
