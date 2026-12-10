# Graph database evaluation for `owm` — draft 2

Status: desk evaluation (2026-12-09), updated with spike measurements (2026-12-10).
Desk claims are marked **verified** (read in the source repository or official docs) or
**reported** (third-party or vendor-comparison sources only); **measured** marks spike
results. The spike harness and full numbers live in the sibling `owm-spike` project
(`RESULTS.md`); [Spike results](#spike-results) summarizes them.

## Decision (2026-12-10)

- **Local mode: LadybugDB**, pinned to one minor version, behind the GraphStore port.
  Two follow-up checks closed the spike's open risks:
  - *Crash recovery.* Re-creating only the full-text index takes 2.9 s at 112k nodes
    (the 43 s build time was the vector index), so `owm` rebuilds it synchronously
    when it opens a store that was not closed cleanly; no degraded recall mode is
    needed.
  - *Offline install.* With no network and no `~/.lbdb` cache,
    `LOAD EXTENSION '<path>'` loads vendored `vector` and `fts` extensions (3.4 MB
    together for linux_amd64) and both indexes work. `owm` ships the extension files
    per platform, pinned by SHA-256, and never runs `INSTALL`.
- **Team mode: not decided.** Neo4j Community over Bolt is the working default and
  ArcadeDB the Apache-2.0 alternative. Decide when team mode is built, after a
  real-embedding quality run and a Bolt compatibility check.
- **Independent of the store:** event log as source of truth, graph-gated ranking,
  PPR in Python, ids resolved through anchors, and hard forgetting by rebuild.

## What `owm` needs from storage

From [the reference design](memory-reference-design.md):

| # | Requirement | Weight |
|---|---|---|
| R1 | Graph, vector kNN and full-text search in one engine, including vector search filtered by a graph scope (hybrid GraphRAG) | high |
| R2 | Embedded, local-first operation from Python, with a fast cold open. The contract starts one subprocess per call: recall within 10 s, ingest within 5 s. | high |
| R3 | Real deletion. `forget` must remove data, not just hide it. | high |
| R4 | Typed k-hop expansion and personalized PageRank. Native is nice to have; computing it in Python over a bounded subgraph of about 2,000 nodes is acceptable. | medium |
| R5 | A team or server mode for shared memory | medium |
| R6 | A permissive license, sustainable maintenance, low API churn | medium |
| R7 | Small install and memory footprint, and offline installation | medium |
| R8 | A GraphRAG ecosystem (Python tooling, Cypher familiarity) | low |

Scale is modest: roughly 10³–10⁶ nodes per project. Raw throughput matters less than
cold-start latency, correctness and operational simplicity.

## Candidates at a glance

| | LadybugDB | HelixDB | ArcadeDB | Neo4j | TerminusDB |
|---|---|---|---|---|---|
| Lineage | Fork of Kùzu after Kùzu was archived in Oct 2025 (reported) | New, Rust | OrientDB lineage, Java | Incumbent, Java | Rust and Prolog, git-for-data |
| License | MIT (verified) | Apache-2.0 (verified; reportedly changed several times) | Apache-2.0 (verified) | GPLv3 Community, commercial Enterprise (verified) | Apache-2.0 (verified); some features Enterprise-only |
| Activity | v0.23.1, 2026-11-29; about 2k stars; 174 open issues (verified) | v3.10.0, 2026-12-09, weekly releases; about 6.4k stars (verified) | 26.12.1, 2026-12-08, monthly; 83 contributors; 979 open issues (verified) | Very active; about 17.5k stars (verified) | 12.1.0-rc7, 2026-12-09; stable is 12.0.x (verified) |
| Deployment | Embedded library (`pip install ladybug`), also Wasm (verified) | Server (Docker) or embedded via `helix-db` + `helix-db-embedded` (reported from docs) | Server, or in-process JVM through the `arcadedb-jvm` Python package (renamed from `arcadedb-embedded` in Nov 2026) (reported) | Server only for Python users | Server (Docker) |
| Query | Cypher over a typed schema (verified) | SDK query DSL, plus a limited Cypher profile in embedded 0.4.0: no `MERGE`, no transactions, indexes not used under `UNWIND` (measured) | SQL, OpenCypher (native engine since 26.1), Gremlin, Bolt wire protocol (reported) | Cypher (verified) | WOQL (datalog), GraphQL, document API (verified) |
| Vector | Built-in vector index (verified) | Native ANN, prefiltered by graph traversal (verified) | JVector-based index, rewritten in 2026 (reported; sources disagree on the details) | Native vector index in Community (verified from docs) | Only in the 12.1 RC (VectorLink 2.0, hybrid with full-text) (verified) |
| Full-text | Built in (verified) | BM25 (verified) | Yes (reported) | Yes (verified) | Hybrid in the 12.1 RC (verified) |
| PageRank / PPR | `algo` extension fails to load on Linux (`libnetworkit.so` missing, 0.22.3 and 0.23.1) (measured) | No PageRank in the Python SDK (measured) | `algo.personalizedPageRank` with weighted sources works (measured) | GDS personalized PageRank with weighted sources works in Community (measured) | None; path queries only (verified) |
| Forgetting | Delete hides; text stays in the database file (measured) | Delete hides; text stays in WAL SSTs and full-text blobs (measured) | Delete hides; buckets clean, full-text index keeps the terms (measured) | Delete hides; on-disk residue not verifiable by byte scan (measured) | Delete creates a commit, and history keeps the data unless it is squashed or purged (verified design) |

## Per-candidate assessment

### LadybugDB: best fit for local mode
- **For:** the only candidate that is a true embedded library with graph, vector and
  full-text together (R1, R2). Measured: baseline-level recall quality, a cold call of
  744 ms p50 and 854 ms p95 at 112k nodes, a 93 ms open, 79 MB of client memory, a
  255 MB store, and a one-package install (28 MB) with no known vulnerabilities. MIT,
  Cypher, ACID. cognee uses it as its default graph store.
- **Against (measured):** after a `kill -9` the full-text index comes back empty in
  20 of 20 runs while the graph and vector index recover; dropping and re-creating it
  restores search. The full-text tokenizer drops digits (`N-003` cannot be found by
  id). Deleted text stays in the database file. The `algo` extension does not load on
  Linux, so there is no native PPR. The `vector` and `fts` extensions download at
  runtime from `extension.ladybugdb.com`, which breaks offline installs and adds an
  unpinned supply-chain hop. Incremental ingest with both indexes costs about 11 ms
  per node in 500-node batches. The native library is opaque to SCA. Also from the
  desk review: a young fork, with past storage-corruption fixes in cognee's pins.
- **Mitigation:** the event log is the source of truth. Vendor and pin the extension
  files and point the extension directory at them; mark clean shutdown and rebuild the
  full-text index after an unclean one; resolve ids through anchors, never full-text;
  compute PPR in Python; implement hard forgetting as a rebuild from the scrubbed log;
  use `COPY` for rebuilds.

### HelixDB: off the shortlist for now
- **For:** Apache-2.0, an embedded mode, native vector and BM25 indexes, and
  baseline-level recall quality once the adapter used the native DSL (measured).
- **Against (measured):** a cold call of 3.7 s p50 and 4.4 s p95, a 600 ms warm vector
  search, a 15-minute build for 112k nodes, and a 1.9 GB store. The embedded Cypher
  profile has no `MERGE` and no transactions, and does not use the unique index under
  `UNWIND` (21 s per 100 rows at 20k nodes), so most of the adapter has to use the DSL.
  Four of 20 crash runs left nodes without their edges. Deleted text stays in WAL and
  full-text files. No PageRank. A 90 MB native library that SCA cannot see into. Also
  from the desk review: weekly releases with large version jumps.
- **Verdict:** recheck when its Cypher profile uses indexes, writes are atomic, and the
  Python SDK catches up with the Rust one.

### ArcadeDB: the fastest server option, with a security caveat
- **For (measured):** the fastest cold call (600 ms p50, 612 ms p95), the closest
  ranking to the baseline (Jaccard 0.92), 20 of 20 crash runs consistent, the smallest
  store (197 MB), 1.7 GB of server memory with a 2 GB heap, working
  `algo.personalizedPageRank`, and an HTTP API that needs no driver at all (`urllib`
  is enough). Apache-2.0.
- **Against:** 65 published security advisories in 2026, 7 of them critical and 33
  high; four more were fixed in 26.12.1 the day before the spike, so 26.11.1 is
  affected. Trivy finds a critical netty CVE in the 26.11.1 image, fixed upstream. The
  full-text index file keeps deleted terms. In-process use needs a JVM (the
  `arcadedb-jvm` wheel is 114 MB with a bundled JRE), which is too slow per
  subprocess. Neo4j-dialect Cypher over Bolt was not tested.
- **Verdict:** the Apache-2.0 team-mode alternative, if it is kept on the latest
  release and off untrusted networks.

### Neo4j: the team-mode default
- **For (measured):** 20 of 20 crash runs consistent, a cold call of 808 ms p50 and
  836 ms p95, baseline-level quality, GDS personalized PageRank in Community, and a
  two-package pure-Python client (Apache-2.0). Its own jars show 4 high CVEs, all
  fixable. Plus the richest GraphRAG ecosystem (desk review).
- **Against:** the heaviest option: a 997 MB image, 2 GB of server memory as
  configured, and a 1.2 GB store. The Debian base image carries about 1,900 Trivy
  findings, mostly OS packages that the database never runs, but they will trip
  scanners. Vector-index recall on the hashed fixture was poor (0.34, and 0.64 with 10×
  oversampling), which needs rechecking with real embeddings. The query procedures
  used are deprecated in favour of `SEARCH`. GPLv3 server; Enterprise-only clustering.
- **Verdict:** the team-mode default for maturity, durability and ecosystem.

### TerminusDB: not recommended for `owm`
- **For:** git-like branching, diff and time travel are conceptually attractive for
  memory, and hybrid search with history is coming in 12.1.
- **Against:** vector search is still a release candidate. It is server-only. It uses
  WOQL or GraphQL instead of Cypher, and has no graph algorithms. Its immutable
  history works against R3: true forgetting needs history to be squashed or purged.
  `owm`'s event log already gives rebuildability and audit, so the versioning adds
  little.
- **Verdict:** no. Borrow the idea of a branchable memory instead (for example,
  memory scoped to a worktree during coordinated rounds).

## Recommendation

1. **Local mode (default):** LadybugDB behind the GraphStore port, pinned, with the
   mitigations above: vendored extensions, a full-text rebuild after an unclean
   shutdown, ids resolved through anchors, PPR in Python, and hard forgetting by
   rebuild.
2. **Team mode:** a Cypher adapter targeting Neo4j Community over Bolt. ArcadeDB is
   the Apache-2.0 alternative; it is faster and lighter but needs prompt patching.
3. **PPR:** computed in Python over the bounded subgraph for every store. Native PPR
   was 8–15× slower (it runs over the whole graph) and no better, so it stays optional
   in the port.
4. **Forgetting:** no store erases on delete. The contract promises that forgotten
   items stop being served at once; physical erasure happens at the next rebuild or
   compaction, which `owm` must run after a `forget` (see
   [the reference design](memory-reference-design.md)).
5. **Baseline and reference:** the in-memory adapter. Every database matched its
   recall quality on the fixture.
6. **Off the shortlist:** HelixDB (speed, atomicity). **Rejected:** TerminusDB.

## Spike results

Synthetic fixture at 111,880 nodes and 172,468 edges, 40 queries with planted ground
truth, hashed bag-of-words embeddings; one WSL2 machine with servers in Docker. The
fixture is built so that structure is informative, so it shows that each store can
carry GraphRAG recall, not how much GraphRAG helps on real OW projects.

| | Baseline | LadybugDB | Neo4j | ArcadeDB | HelixDB |
|---|---|---|---|---|---|
| recall@10 / nDCG@10 (graph-gated) | 0.415 / 0.386 | 0.395 / 0.366 | 0.450 / 0.410 | 0.435 / 0.399 | 0.415 / 0.387 |
| Decoys in top 10 (vector-only: 1.2–2.9) | 0 | 0 | 0 | 0 | 0 |
| Cold call p50 / p95 | — | 744 / 854 ms | 808 / 836 ms | 600 / 612 ms | 3,684 / 4,399 ms |
| Build (load + index) | — | 19 + 43 s | 57 + 7 s | 20 + 17 s | 549 + 347 s |
| Store / memory | — | 255 MB / +79 MB | 1.2 GB / 2.1 GiB | 197 MB / 1.7 GiB | 1.9 GB / +55 MB |
| Crash runs consistent | — | 20/20 data, full-text lost | 20/20 | 20/20 | 16/20 |
| Deleted text on disk | — | yes | unverifiable | full-text index | yes |
| Client packages / known CVEs | — | 1 / 0 | 2 / 0 | 7 / 0 (HTTP) | 9 / 0 |
| Server image findings (critical/high) | — | — | 3 / 261, mostly OS base | 1 / 11 | — |

Not done: 50 crash runs per store (20 were run), Bolt compatibility of ArcadeDB with
the Neo4j adapter, a resident-daemon latency comparison, and a quality run on real OW
evaluation scenarios with a semantic embedding model. The last is the next step
before committing.

## Sources

- [LadybugDB repository](https://github.com/LadybugDB/ladybug)
- [Kùzu to Ladybug](https://thedataquarry.com/blog/from-kuzu-to-ladybug/)
- [Kùzu's legacy (gdotv)](https://gdotv.com/blog/kuzu-legacy-embedded-graph-database-landscape/)
- [LadybugDB graph algorithms](https://docs.ladybugdb.com/get-started/graph-algorithms/)
- [LadybugDB vs HelixDB (vendor)](https://ladybugdb.com/ladybugdb-vs-helixdb/)
- [HelixDB repository](https://github.com/HelixDB/helix-db)
- [HelixDB embedded database docs](https://docs.helix-db.com/database/helix-db/start-here/local-development/embedded-database.md)
- [ArcadeDB repository](https://github.com/ArcadeData/arcadedb)
- [ArcadeDB in Python (SciPy 2026)](https://proceedings.scipy.org/articles/fwvt2525)
- [arcadedb-jvm on PyPI](https://pypi.org/project/arcadedb-jvm/26.12.1.dev2/)
- [ArcadeDB graph algorithms](https://docs.arcadedb.com/arcadedb/reference/graph-algorithms/chapter)
- [ArcadeDB 26.9.1 release](https://arcadedb.com/blog/arcadedb-26-9-1/)
- [ArcadeDB GraphRAG database comparison (vendor)](https://arcadedb.com/blog/open-source-knowledge-graph-graphrag-databases-compared/)
- [Neo4j vector indexes](https://neo4j.com/docs/cypher-manual/current/indexes/search-indexes/vector-indexes/)
- [Neo4j GDS PageRank](https://neo4j.com/docs/graph-data-science/current/algorithms/page-rank/)
- [Neo4j GDS introduction](https://neo4j.com/docs/graph-data-science/current/introduction/)
- [TerminusDB repository](https://github.com/terminusdb/terminusdb)
- [TerminusDB 12.1 release](https://terminusdb.com/releases/12-1/)
- [TerminusDB (Wikipedia)](https://en.wikipedia.org/wiki/TerminusDB)
- cognee `pyproject.toml` at commit `351fc32` (LadybugDB pins and defect notes)
- [HelixDB docs (llms-full.txt)](https://docs.helix-db.com/llms-full.txt)
- GitHub security advisories for each repository, and Trivy 0.76.2 and pip-audit 2.10.1 scans (spike `results/supply.json`)
