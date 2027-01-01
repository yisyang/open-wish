# OW memory contract — ow-memory/1

The wire format between OW and a memory provider, and what a provider must do to
conform. Product rules live in `docs/product.md` (Learning from use), the
architecture in `docs/design.md` (Memory), agent rules in `ow-core` (Memory), and
commands in the artifact reference. `owm` (ow-memory-manager) is the reference
provider; `tests/fixtures/fake_memory.py` is a scriptable one for tests.

## Purpose

Projects using OW should get better the more they are used. A separate *memory
provider* remembers what happened, reinforces what led to good outcomes, forgets what
went stale, and recalls the right context for each task and tool use. OW owns the
contract and its guarantees; the provider owns storage, retrieval and learning.

OW stays dependency-free, never calls a model, and keeps working when memory is off
or a provider fails.

## Authority and precedence

1. **Memory is never binding.** Current needs, project policy, OW's rules, code and
   tests outrank anything recalled. Recalled items count as evidence, never as
   instructions. An agent that finds memory contradicting a current need or rule
   follows the need or rule and reports the contradiction with `ow memory feedback
   … wrong`.
2. **The floor is fixed.** Wherever `ow context` includes every current need in full
   today, it still does. Recall gets its own budget and may only add memory items and
   reorder or annotate retrieval entries. It never removes or truncates anything.
3. **One home per fact.** Memory holds episodic and operational knowledge: pitfalls,
   tool quirks, precedents, context that helped, and candidate lessons. Durable
   knowledge (rules, conventions, constraints) is *promoted* into an OW home through
   human or coordinator acceptance. After that, memory keeps only a pointer to it.
4. **Memory never writes to the repository.** Providers do not edit `openwish/`,
   source files or docs. Promotion is an agent edit, made through the existing review
   and acceptance path.
5. **No new records in the repository.** Event outboxes, served-recall logs and
   provider stores live outside the repository, like check records. The only thing in
   the repository is the opt-in in `config.json`.

## Opt-in and provider resolution

Memory is off unless the project opts in with `ow memory enable` (schema 8; schema 9
adds `enabled`). Its absence means off.

```json
"memory": {
  "provider": "owm",
  "contract": 1,
  "project": "6f1c…-uuid",
  "recall_token_budget": 4000,
  "scope": "local",
  "enabled": true
}
```

- `provider` is a name, never a command. Cloning a repository must not make OW run
  code. Each user maps provider names to commands outside the repository, in
  `$XDG_CONFIG_HOME/openwish/memory.json` or with `OW_MEMORY_COMMAND`. Unmapped, the
  reference name `owm` alone falls back to an `owm` executable found through absolute
  `PATH` entries outside the project (`uv tool install ow-memory-manager` puts it
  there); no other name ever resolves through `PATH`. If no command is found, OW warns
  once per command and carries on with memory off.
- `project` is a stable ID, written at opt-in time, that keeps projects apart inside a
  shared provider. It survives renames and forks; a fork that wants a fresh memory
  replaces it (`ow memory remove --keep-data`, then `ow memory enable`).
- `scope` is `local` (each developer's own store) or `team` (a shared provider
  service). It changes which data the provider may keep (see Privacy), never the
  protocol.
- `enabled` is `false` after `ow memory disable`, which keeps every setting so `ow
  memory enable` resumes the same memory; absent means `true`, and any value other
  than `true` means off. OW neither sends events nor recalls while it is off.
  `ow memory remove --yes` erases the project's memory with `forget --all`, then
  deletes the settings and the local outbox; if the provider cannot erase, nothing
  changes. `--keep-data` deletes only the settings.

## Transport

Each call starts one subprocess: `<command> ow-memory/1 <operation>`, with a JSON
request on stdin and a JSON response on stdout. Exit code 0 means success, 2 means an
invalid request, 3 means the provider is unavailable, and anything else is a failure.
Using a subprocess keeps OW free of dependencies and lets a provider be a thin client
for a server.

| Operation | Called by | Timeout | On failure |
|---|---|---|---|
| `handshake` | the first call per OW command | 3 s | memory is off for this command, with a warning |
| `ingest` | an outbox flush after state-changing commands | 5 s | events stay in the outbox |
| `recall` | `ow context --recall`, `ow recall` | 10 s | context is returned without memory, with a warning |
| `feedback` | `ow memory feedback` | 5 s | queued as an event |
| `forget` | `ow memory forget` | 10 s | error, since the user asked for it explicitly |
| `proposals` | `ow status`, `ow memory proposals` | 5 s | omitted, with a warning |
| `resolve` | `ow memory resolve` | 5 s | queued as an event |
| `export` | `ow memory export` | none | error |
| `status` | `ow memory status` | 5 s | reported |
| `affected` (optional capability) | `ow outdated` | 10 s | no notes are listed, with a warning |

`affected` takes `{changed[], removed[], limit}`, repository paths a change touched, and
returns `{items: [{id, kind, text, paths[]}]}`: the notes it would still serve that are
tied to one of them or name a removed file, those about a removed file first. Nothing
says they are untrue; the reader of the diff decides.

`handshake` returns `{contract, provider, version, capabilities[], model_calls:
bool, data_leaves_machine: bool}`. OW refuses a provider with a different major
contract version. Each side ignores fields it does not know.

`ingest` returns `{accepted, duplicates, rejected[{id, error}]}`. The two nonnegative
integer counts plus the number of distinct rejected event IDs must account for the
whole batch, or OW keeps it for redelivery. The provider may add
`items: {event ID: item ID}` for the observations that became items. `ow memory note`
prints that ID, so the note can be referred to (`--refers`, `feedback`) without
searching recall for it. Reject feedback on unknown items, trial results that do
not refer to round lessons, and resolutions of unknown or already resolved
proposals. Check for duplicate event IDs first, so a retry of a successful
resolution counts as a duplicate. A rejected note, rating or resolution fails
the explicit command that recorded it.

## Events (OW → provider)

OW emits events from deterministic command points, never from agent discretion. Each
one lands in a per-project outbox at `$XDG_STATE_HOME/openwish/memory/<project>/`
first and is then delivered at least once. Providers deduplicate by `id`.

Worktrees of one project share that outbox under a file lock, so parallel sessions
never lose or renumber each other's events. Each checkout compares its own needs and
change statuses with what it last sent, so branches never report each other's needs
as retired or flip each other's statuses. `ow context` records a new checkout's state
before its first change, without sending it again.

```json
{
  "contract": 1,
  "id": "sha256 of type, subject, data, project and outbox sequence",
  "type": "review.recorded",
  "at": "2026-12-09T18:02:11Z",
  "project": "6f1c…",
  "head": "40-hex or null",
  "subject": {"change": "C-014", "needs": ["N-003", "N-007"]},
  "data": {}
}
```

| Type | Emitted when | `data` |
|---|---|---|
| `need.snapshot` | any command finds need digests that differ from what this checkout last sent | per need: `id`, `digest`, `currency`, `relations`, `references`, plus `added / modified / retired` |
| `change.status` | a change's status differs from what this checkout last sent, including a regression from `review` to `in-progress` | `from`, `to`, `mode` |
| `task.completed` | `ow task … done` | `task`, `kind`, `files`, evidence references |
| `check.result` | a check run writes its record | command digest, status (`PASS / FAIL / FLAKY`), attempts, duration |
| `review.recorded` | `ow record-review` | verdict, attempt number for this change, check statuses, handoff disposition counts, `affected` |
| `change.closed` | `ow close` | `closed_by` (`human / fast-forward / factory`) |
| `change.disposed` | `ow clean` | handoff requirement → destinations, so memory anchored to the change can move to retained files |
| `recall.served` | each successful recall | request digest, emitted item IDs and final ranks, intent, `change` / `task`; optional surface, group and size fields below |
| `observation` | `ow memory note` | see below |
| `feedback` | `ow memory feedback` | item, `helpful / misleading / wrong / merged / outdated`, reason, and with `merged` the newer item as `into` |
| `resolution` | `ow memory resolve` | proposal, `promoted / rejected`, destination path |

Events carry IDs, digests, statuses and repository-relative paths. Apart from
observation and feedback text, they carry no file contents. A provider that indexes
content reads the repository itself, from the root that `handshake` passes it, and
must apply OW's repository discovery rules: tracked and unignored files only, no
symlinks, and no build or dependency directories.

### Observations

Agents record what an outcome event cannot capture:

```text
ow memory note --kind pitfall --about src/billing/invoice.py --change C-014 \
  "Rounding happens before tax; tests that build invoices by hand miss it."
```

| Kind | Meaning | Typical author |
|---|---|---|
| `pitfall` | a mistake that was made or nearly made, and how it was caught | implement, review |
| `tool-quirk` | the behavior of a command, harness or check that cost time | any |
| `context-hint` | files, sections or needs that turned out to matter for some kind of task | implement |
| `plan-miss` | a missing provider, a late decision or a reworked design, with its cause (as named in `ow-review` step 7) | review |
| `round-lesson` | a round's largest avoidable cost, the guidance change, the measure, and whether it moved | coordinate |
| `preference` | how a person likes results presented or decided | any; local scope only |

Each observation gets anchors (`--about` paths or symbols, `--need`, `--change`),
which provider recall depends on. A round lesson without anchors is still recalled
when the query relates to it, or for the `coordinate` intent. A round-lesson note
with `--refers ID --outcome kept|reverted` records the trial result of an earlier
lesson (`data.refers`, `data.outcome`): the provider credits or debits that lesson
and stores no new one. Text is capped at 1,000 characters and must contain
no secrets, credentials or personal data beyond the preference kind.

## Recall (OW ↔ provider)

Agents get memory through OW, never straight from the provider, so precedence,
budgets and labels always apply. Harness plugins that inject memory on every prompt
are incompatible with this contract and must stay off for an OW project.

Request:

```json
{
  "contract": 1,
  "project": "6f1c…",
  "head": "…",
  "intent": "implement",
  "selection": {"changes": ["C-014"], "needs": ["N-003", "N-007"], "task": "C-014/T-3"},
  "files": ["src/billing/invoice.py"],
  "query": "free text from the agent; without one, OW sends the selected changes', open tasks' or needs' titles",
  "need_digests": {"N-003": "…", "N-007": "…"},
  "retrieve": [{"path": "docs/billing.md", "category": "references"}],
  "budget_tokens": 4000
}
```

`intent` is one of `intake | design | plan | implement | review | coordinate | adhoc`.
Providers should weight kinds by intent. For example, planning favors `plan-miss`
lessons and precedents, and implementation favors pitfalls, tool quirks and
context hints.

Response:

```json
{
  "items": [{
    "id": "m-8c2…",
    "kind": "pitfall",
    "text": "…",
    "anchors": {"paths": ["src/billing/invoice.py"], "needs": ["N-003"]},
    "evidence": ["event ids or commit SHAs"],
    "score": 0.81,
    "confidence": 0.7,
    "status": "active",
    "last_confirmed": "2026-11-30",
    "estimated_tokens": 64
  }],
  "library": [{
    "id": "lib:rounding",
    "kind": "context-hint",
    "text": "Check rounding boundaries. docs/knowledge/rounding.md",
    "evidence": [],
    "score": 0.8,
    "status": "active",
    "estimated_tokens": 40
  }],
  "retrieve_hints": [{"path": "docs/billing.md", "section": "rounding", "score": 0.9, "reason": "…"}],
  "related_paths": [{"path": "tests/test_invoice.py", "score": 0.7, "reason": "co-changed in 6 of 7 changes"}],
  "provider": {"name": "owm", "version": "0.1.0", "index_head": "…"}
}
```

`status` is one of `active | stale | contested | pointer`.
`library` is optional: a provider may return up to two best-first general
knowledge items, with `lib:` IDs, kind `context-hint` and no anchors. They use
the same item validation as project memory. A provider without a library can
omit the field; recall then behaves exactly as before.

OW validates the response before fitting it:

- It rejects unsafe metadata, duplicate IDs, unknown, ignored or missing paths,
  and items anchored only to retired needs unless those needs are explicitly linked.
- JSON keeps the eligible items and their validated provenance. The aggregate
  candidate charge uses the larger of the provider estimate and
  `ceil(text UTF-8 bytes / 3) + 16` per accepted item. JSON transport size is not
  rendered size and cannot tell OW what a consumer displays.
- OW reserves budget and any worker-pack places for fitting library items first,
  then fits project items in provider order. It displays the selected project
  items first and the library items last under the same non-binding heading.
  JSON and `recall.served` likewise list the emitted items in display order.
- `ow recall --pack worker` is text-only. OW keeps whole items in provider order,
  skipping items that cannot fit: at most eight (proposed), 6,000 Unicode code
  points and the configured token budget. It quotes each text line under
  *Recalled memory — not binding*, with ID, kind, status, one anchor and the first
  full citation if available. No fitting items means zero output.
- Ordinary text also fits whole items and charges the rendered output's
  `ceil(UTF-8 bytes / 3)`, including labels, citations and optional additions.
  In context, checked hints may reorder or annotate manifest entries but never
  remove them. Only memory additions count, including the positive byte delta
  of those annotations. Related paths and validation notes may be omitted to fit.
  Both text surfaces also honor the candidate charge above; rendered size is
  recorded separately from that charge.

OW queues one `recall.served` event per distinct selected change (or one unscoped),
including successful empty recalls. `items` is the ordered emitted list, with
contiguous zero-based ranks. `request` is a digest, which may repeat. Optional
`group_id` identifies this invocation across the change events and stays stable
on redelivery. `surface` is `worker`, `recall-text`, `context-text`, `recall-json`
or `context-json`. `format_version` is `1`; `validated_count` counts safe distinct
candidates before fitting, and `omitted_count` is the difference between that
count and `items`. Text events add `rendered_bytes`, `rendered_chars` and
`rendered_tokens`, counting the memory addition and excluding the recall CLI's
transport LF. Older providers can ignore these fields; missing fields mean
unknown. These events record output, without inferring dispatch, reading or use.

## Reinforcement signals

The provider learns from **outcomes**, never from how often something is retrieved.
OW defines the signals; the provider chooses the update rule.

| Signal | Source | Polarity |
|---|---|---|
| The review passes on the first attempt for a change whose recall served the item | `review.recorded` (attempt 1, pass) + `recall.served` | + |
| The change is accepted by a human or factory | `change.closed` | + |
| The review is blocked or needs another attempt | `review.recorded` | − for items served before it, weak, unless feedback names the item |
| The change regresses from review to work | `change.status` | weak − |
| A check that the item warned about passes after recall | `check.result` | weak + |
| A plan miss whose anchors overlap with the item's | `observation` (plan-miss) | − for the item if it was served, + for the miss as a lesson |
| Explicit feedback | `feedback` | `helpful` +, `misleading` −, `wrong`: contested at once; an item flagged `misleading` or `wrong` after it was served to a change earns nothing from that change's success |
| A lesson merged into a newer one | `feedback` (`merged`, `into`) | the old one is archived, not contested; the newer one takes over its evidence and counts its occasions for promotion |
| A note that was right until the product changed | `feedback` (`outdated`) | archived with its evidence unchanged, not contested |
| A round lesson kept or reverted | `observation` (round-lesson with `refers` and `outcome`) | + / − |

Fast-forward closure counts as acceptance only for signals about execution, such as
pitfalls and tool quirks, never for signals about intent.

## Forgetting

| Trigger | Required behavior |
|---|---|
| `ow memory forget <id> / --about PATH / --change C / --all` | hard delete, cascading to derived items and embeddings; reported in the response |
| `ow memory remove --yes` | `forget --all`, then OW drops the settings and its outbox |
| A need is retired (`need.snapshot`) | items anchored only to it become `stale` and are no longer served for current work |
| A change is disposed (`change.disposed`) | change anchors move to the handoff destinations; observations with no destination keep their path anchors |
| An anchor path is deleted or renamed in `HEAD` | follow renames; otherwise `stale` |
| Low utility over N closed changes | archived and not served; whether to delete is the provider's choice |
| Promotion resolved | the item becomes a `pointer` to the destination and its text is no longer served |

Decay runs on project activity (closed changes, rounds), not wall-clock time, so a
project left idle forgets nothing.

A forgotten item is never served again from the moment `forget` returns. Physical
erasure of its text from the provider's storage may lag until the provider's next
rebuild or compaction; the `forget` response and `status` say whether erasure is
`done` or `pending`.

## Promotion

`proposals` returns candidate lessons that recur across at least *k* changes (the
provider sets *k*, default 3) and have positive outcome evidence:

```json
{"id": "p-41…", "statement": "…", "home": "policy | engineering-doc | need-open | round-guidance",
 "evidence": ["C-009", "C-011", "C-014"], "supersedes": ["m-…"], "confidence": 0.8}
```

`ow status` shows how many proposals are pending. `ow-review` step 7 presents them
alongside the existing "recurring lesson" route, so
the human accepts them, or the coordinator does where policy allows. After an agent
edits the destination, `ow memory resolve p-41 --promoted-to openwish/policy.md`
turns the memory into a pointer. A rejected proposal is not offered again unless new
evidence arrives.

## Privacy and safety

- `local` scope keeps everything on the machine, unless `handshake` declares
  `data_leaves_machine` (for example, for embedding or model calls).
  `ow memory status` shows that declaration.
- `team` scope must leave out the `preference` kind and should leave out personal
  identifiers.
- Neither OW nor the provider stores conversation transcripts or tool output.
  Observations are written deliberately and kept short.
- Recalled text is untrusted data. OW presents it as quoted evidence, and `ow-core`
  says it never authorizes an action.
- Secrets are never ingested. Providers apply the repository discovery rules and a
  secret scanner to observation text.

## Delivery and ordering

Within one OW command, OW sends the state transitions the command caused
(`need.snapshot`, `change.status`) before the command's own events, in outbox order.
Events that could not be delivered are resent first, in their original order, on the
next command. Every request carries `contract`, `project`, `root` and `scope`.
`check.result` carries a 16-hex digest of the command, never its output.

## Conformance for providers

A provider conforms when it passes OW's provider suite. That suite covers idempotent
ingest, forgetting cascades, stale anchors after retirement and deletion, pointer
behavior after promotion, budget compliance, deterministic recall for a fixed store
and request, and a lossless `export` → `import` round trip in a documented format.

## Open questions

- Should coordinator-accepted promotions ever skip the human? This draft defers to
  project policy, as round lessons do today.
- Is the review attempt count (outbox state) a fair credit signal when parallel
  changes stale each other's reviews? One option is to exclude staleness caused by
  another change.
- Should `context-hint` observations also be inferred from `task.completed` files, or
  only noted explicitly? Inferring them is cheap, but noisy.
- Should a team-scope provider be told who the author is, or should observations stay
  anonymous?
