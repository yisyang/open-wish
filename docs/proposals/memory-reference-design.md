# Reference memory provider (`owm`) — draft 1

Status: proposal. `owm` is a working name for a separate project that implements
[the OW memory contract](../memory-contract.md). It is not part of OW and is allowed its
own dependencies and model calls. Storage is LadybugDB embedded for local mode and
Neo4j Community over Bolt (or ArcadeDB) for team mode, as measured in
[the graph database evaluation](memory-graph-db-evaluation.md).

## Goals

- **Quality first.** Recall the few items that change an outcome, with provenance,
  inside a small budget. GraphRAG (graph structure plus vector similarity) is the
  default retrieval method.
- **Learns from outcomes.** Reinforcement comes from OW's review, acceptance, check
  and round signals, not from usage counts.
- **Rebuildable and forgettable.** An append-only event log is the source of truth.
  Graph, vectors and scores are projections that can be rebuilt after a forget, a
  model change or a database swap.
- **Local first.** The default runs embedded, on one machine, with local embeddings.
  Team mode runs the same core behind a small service.

## Architecture

```text
OW ──ow-memory/1 (stdio JSON)──▶ owm CLI ─┬─▶ ingest ──▶ event log (SQLite, append-only, tombstones)
                                          │                 │
                                          │                 ▼
                                          │           projectors ──▶ GraphStore port (graph + vector + text)
                                          │                 ▲              ▲
                                          │   repo indexer ─┘              │
                                          │   (files, symbols, co-change)  │
                                          ├─▶ learner (scores, consolidation, promotion, decay)
                                          └─▶ recall (seed → expand → rank → pack) ──┘
```

- **Event log:** contract events, observations, feedback and resolutions, plus
  internal events: index runs, consolidation runs and forget tombstones. SQLite in
  local mode. A forget writes a tombstone, then re-projects the affected subgraph.
  None of the measured stores erases deleted text from disk, so a forget also
  schedules a rebuild (or the store's compaction) and scrubs the log entries;
  `status` reports forgets still awaiting erasure.
- **GraphStore port:** a narrow interface, so the database is replaceable:
  upserting nodes and edges, typed k-hop expansion, vector kNN with a filter,
  full-text search, transactions, deleting by provenance, and export. Personalized
  PageRank runs in Python over the bounded subgraph the port returns; a native one is
  optional, since the spike found it slower and no better. Each adapter has to pass
  the port's own test suite. The local adapter also marks a clean shutdown and
  rebuilds its full-text index after an unclean one (LadybugDB loses full-text
  entries on crash recovery), and ids are resolved through anchors, never full-text.
- **Embeddings:** a local model by default (a small ONNX text-embedding model). An
  API model is optional and declared in `handshake`. Vectors are stored with their
  model ID, so a model change re-embeds instead of mixing vectors.

## Graph model

| Node | Source | Key properties |
|---|---|---|
| `Need` | `need.snapshot` + repository | id, digest, currency, title, outcome, text embedding |
| `Change` | events (transient) | id, status, attempts, closed_by |
| `File`, `Section`, `Symbol` | repo indexer | path, anchor, kind, digest, text-chunk embedding |
| `Commit` | git | sha, time |
| `Check` | `check.result` | command digest, pass / flaky history |
| `Observation` | `observation` | kind, text, author scope, embedding |
| `Lesson` | learner (consolidated observations) | statement, kind, α, β, status, embedding |
| `Recall` | `recall.served` | intent, request digest, served ranks |

| Edge | Meaning |
|---|---|
| `ANCHORS` | Observation / Lesson → File, Symbol, Need, Change |
| `DERIVED_FROM` | Lesson → Observation (drives forgetting cascades) |
| `EVIDENCES` | Event / Change → Lesson, with polarity and weight |
| `SUPERSEDES`, `CONTRADICTS` | Lesson → Lesson |
| `REQUIRES`, `CONSTRAINS` | Need → Need (mirrors OW relations) |
| `REFERENCES` | Need → File / Section (mirrors need references) |
| `TOUCHED` | Change / Task → File (from `task.completed`) |
| `CO_CHANGED` | File ↔ File, weighted from git history and changes |
| `CONTAINS`, `IMPORTS`, `CALLS` | structure and code graph from the indexer |
| `SERVED` | Recall → Lesson / Observation, with rank |
| `PROMOTED_TO` | Lesson → File / Section (pointer) |

## Recall pipeline

1. **Seed.** Exact anchors from the request (needs, change, task files), plus
   full-text matches and vector kNN on `query` and on the task's acceptance text.
2. **Expand.** Personalized PageRank from the seeds over typed edges, with edge-type
   weights tuned per intent, capped at about 2,000 nodes and 3 hops. This is the
   step that justifies a graph: it surfaces pitfalls on files that co-change with the
   task's files, lessons about needs the task's need constrains, and precedents from
   changes that touched the same symbols.
3. **Rank.** Only memory the expansion reached is a candidate, so lexical look-alikes
   elsewhere in the project are never served. Each item's score multiplies four
   factors: relevance (vector similarity × normalized PPR mass^0.3; an additive mix
   let hub lessons crowd out the relevant ones in the spike), utility (the posterior mean of the Lesson's Beta(α, β), with a
   small exploration bonus for new items), anchor freshness (a digest match on `HEAD`
   versus a changed or renamed anchor), and an intent prior for its kind.
4. **Pack.** Collapse duplicates by `SUPERSEDES`, diversify with MMR, fit the budget,
   attach provenance, and add `retrieve_hints` (sections whose chunks ranked high)
   and `related_paths` (co-change neighbours).
5. **Log.** Serving is itself an event, so credit can be assigned later.

The answer is retrieval only; no model writes it. If an LLM is configured, its only
use is in consolidation (below).

## Learning

- **Credit assignment.** When an outcome event arrives, find the `Recall` nodes for
  that change and update α and β on the items served, weighted by rank and by the
  signal's strength (see the contract's signal table). Explicit feedback that names
  an item outweighs diffuse outcome credit.
- **Consolidation**, after each closed change or round: cluster new observations by
  shared anchors and embedding similarity. A cluster that crosses *n* changes becomes
  or updates a `Lesson`. With an LLM, the lesson statement is a summary that cites its
  observations. Without one, it is the most representative observation, verbatim.
  New lessons inherit evidence and are checked against existing lessons for
  `SUPERSEDES` and `CONTRADICTS`.
- **Contradictions.** Both lessons become `contested`, are served together with a
  label, and are resolved by outcomes or by human feedback.
- **Decay.** At each closed change, α and β shrink toward the prior by a factor `γ`
  (about 0.97), so evidence fades with project activity. Lessons whose utility stays
  below a threshold for N changes are archived.
- **Promotion.** A lesson becomes a proposal when its evidence covers at least *k*
  changes, its utility clears a high bar, it is not contested, and its anchors span
  more than one change. A rejected proposal records a reason and waits for new
  evidence.

## Repo indexer

- Uses OW's file rules: tracked and unignored files, no symlinks, no build or
  dependency directories.
- Markdown splits by heading into `Section`s, matching OW's anchors so
  `ow section` can retrieve them. Source files split by symbol (tree-sitter where a
  grammar exists, line windows otherwise).
- `CO_CHANGED` comes from the last N commits plus `task.completed` events, with large
  mechanical commits downweighted.
- Incremental: re-index files whose digest changed since `index_head`.

## Modes and operations

- **Local** (default): one process per call, embedded database, store in
  `$XDG_DATA_HOME/owm/<project>/`. Calls must stay inside the contract timeouts, so
  re-indexing and consolidation run in the background after `ingest` returns.
- **Team:** `owm serve` hosts the same core. The CLI becomes a thin client. Projects
  are isolated by OW project ID, and preferences are excluded.
- `owm export` / `import` produce a JSONL dump of the event log. Rebuilding replays
  it, which also migrates between databases.

## Evaluation plan

1. Ship the port test suite and an in-memory adapter (Python dicts, plus brute-force
   vectors and PPR) as the quality baseline. Compare every database adapter's recall
   against it on the same fixtures.
2. Recall quality on OW evaluation scenarios: precision@k of served items that an
   oracle marks as relevant, budget use, latency p95.
3. End-to-end through OW's skill evaluations: memory off, `owm` with the in-memory
   adapter, `owm` with the chosen database, and a poisoned store. Report first-pass
   review rate, plan misses, tokens and time.
4. Forgetting: after `forget` and after need retirement, no served item derives from
   forgotten or retired sources.
