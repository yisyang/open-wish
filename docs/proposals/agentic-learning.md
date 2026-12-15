# Agentic learning: which lessons should change the next task?

**Proposal · 2026-12-15 · OpenWish (OW), owm, Mochi and CapOL**

The memory-review worktrees implement the OW renderer and optional served fields
in §1 and the synthetic regression and replay suite in §8. Using the renderer in
the two round builders, the held-out execution tests and the learning-policy
changes remain proposals.

Start by fixing what reaches a worker. Then change what earns credit. In four
CapOL task packs, OW recorded 149 item appearances but only 27 complete lesson
texts survived the pack builders. A compact eight-item format delivered 32
complete lessons for about half the prompt cost. Replaying the history with
only ratings and trial outcomes preserved all four first choices, but cut the
number of items above the promotion utility threshold from 69 to 27.

Those are delivery and ranking results. We still don't know whether the workers
would have made fewer mistakes. **The success measure is fewer repeat mistakes
on later, independently checked work at the same quality bar.** A store that
grows, collects positive ratings and serves the same lessons more often can fail
that test.

## Decisions at a glance

| Question | Recommended starting point | What needs an operator decision |
|---|---|---|
| 1. What goes in a worker pack? | At most eight complete, quoted items within 6,000 characters and the OW token budget. Account for the actual rendering once in OW. | Only a larger budget or a different cost/coverage tradeoff after the pilot. |
| 2. Who gets credit? | Rank on direct ratings and trial outcomes. Keep change outcomes for evaluation; test bounded automatic credit in shadow. | Whether to enable automatic item credit after evidence of benefit. |
| 3. Which lessons should coordinators see? | Reserve two of five places for open trials; reconcile **all** trials against the round record. | Who may judge a trial, and whether an inconclusive trial may be extended. |
| 4. When does repetition justify a rule? | Three independent occasions; add rare identifier matching. Surface recurrence separately from evidence that a remedy worked. | Accept, reject or delegate each durable edit under project policy. |
| 5. What gets written automatically? | Typed terminal check outcomes through OW. Keep text exceptional, attributed and redacted before queuing. | Allowed sources, retention, project boundaries and any expansion of automatic prose. |
| 6. What expires? | Keep activity decay. Check facts against the current checkout, suppress contradictions and review drift. | Retention or hard deletion beyond explicit forget; authority to settle disputed facts. |
| 7. What should agents do? | One scoped recall, one verification step, selective feedback with a reason; no note quota. Same practice inside and outside rounds. | Any change to review or acceptance authority. None needed here. |
| 8. How do we know it helps? | Deterministic regression suite, time-ordered replay, then paired executable tasks with a memory-off control. | Budget and approval for agent trials or any randomization on live work. |

Keep the [product guarantees](../product.md#learning-from-use) and
[memory contract](../memory-contract.md). One local provider per project; OW
owns the client, validation, budgets and ordered outbox. owm owns the local
event log, projections, graph and retrieval. Use its existing pinned local
embeddings or hash fallback. No generative calls in either program, network
learning service, transcript store, second prompt injector or provider edits to
the repository. The working agent can explain a surprise during its existing
turn. A human, or a coordinator with delegated authority, accepts durable rules
in their existing home. Needs, policy, OW rules, code and tests outrank memory.
Memory failure must leave the complete ordinary workflow available.

## What the research supports

The distinction that matters is **retrying the same problem, transferring a
procedure, and proving that the procedure helped on new work**. They require
different evidence. The results below are the authors' measurements, including
recent preprints, not expected gains for these projects.

| Evidence | Finding and limit | Design consequence |
|---|---|---|
| [Reflexion](https://arxiv.org/abs/2303.11366), [ExpeL](https://arxiv.org/abs/2308.10144) | Verbal feedback can improve subsequent attempts. ExpeL goes further, extracting lessons from training tasks for use on other tasks. Success after retries on one problem doesn't demonstrate transfer. | Record the condition, failure, correction and check. Count a later independent task, not another attempt, as recurrence. |
| [Voyager](https://arxiv.org/abs/2305.16291), [Agent Workflow Memory](https://arxiv.org/abs/2409.07429) | Reusable executable skills in Minecraft and induced workflows in web navigation can transfer. AWM reports **relative** success gains of 24.6% and 51.1% on Mind2Web and WebArena. Neither tests repository policy. | Where a lesson is mechanically checkable, prefer a tested tool, fixture or check over a paragraph every worker must remember. |
| [Dynamic Cheatsheet](https://arxiv.org/abs/2504.07952), [ACE](https://arxiv.org/abs/2510.04618) | Short reusable strategies and incremental playbook updates can outperform starting over. ACE separates generation, reflection and curation to avoid losing details in repeated rewrites. Results include AppWorld and finance, with model work to maintain context. | Keep attributable, reversible entries. Let workers explain, owm group and the reviewer decide. Avoid rewriting a whole guide from a rolling summary. |
| [ReasoningBank, Table 2](https://arxiv.org/html/2509.25140v1) | Distilling strategies from successes **and** failures increased SWE-Bench Verified resolution from 34.2% to 38.8% and 54.0% to 57.4% for two Gemini configurations, with fewer steps. It uses model judgments and extraction. | Ask for a specific recovery or missed precondition. Those numbers don't establish that automatic event scoring reproduces model-written lessons. |
| [SWE-ContextBench, v1](https://arxiv.org/html/2602.08316v1), [VibeMemBench](https://arxiv.org/abs/2609.23570) | On 99 related coding tasks, resolution was 26.26% without experience, 34.34% with an oracle-selected summary, **22.22%** with free summary reuse. VibeMemBench selected 111 targets known to benefit in a reference setting; even there 11 of 12 solver/system pairs failed to beat memory off. | Compare no memory, retrieved memory and a separately selected best available lesson. If only the last helps, fix selection or delivery before collecting more notes. |
| [Mem0](https://arxiv.org/abs/2504.19413), [Zep](https://arxiv.org/html/2501.13956v1), [A-MEM](https://arxiv.org/abs/2502.12110), [LongMemEval](https://arxiv.org/abs/2410.10813) | Fact extraction, temporal validity, linked notes, updates and abstention are useful memory patterns. These studies largely measure conversational QA, often with different judges and model costs. | Borrow explicit provenance, validity and abstention tests. They give little reason to replace the local graph or to infer that better QA means better code. |

Two counterweights matter. [Randomized Block Curation](https://arxiv.org/html/2610.18427v1)
reports a mean score of 66.9 versus 55.5 with the whole playbook, 54.1 without
one and 53.8 with self-judged selection. It randomized block inclusion on
practice tasks **and** selected among several playbooks, including none, before
held-out evaluation. This is encouraging evidence for testing curation, not a
free gain from a scoring formula: it used extra runs on AppWorld, WebShop and
ALFWorld. And [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) found
no general coding success gain from repository context files and over 20%
higher inference cost on average. Even correct information has a carrying cost.

## Local evidence and cost assumptions

The December 14 review measured installed OW `1.0.0rc14` and owm `0.2.4`,
LadybugDB, `potion-base-8M@bf8b056651a2/1`, 4,000 estimated recall tokens per
project. “Review build” below means the two uncommitted memory-review worktrees,
including task-file selection and rare-name ranking. The proposals below are
additional changes.

| December snapshot | CapOL | Mochi |
|---|---:|---:|
| Events excluding tombstones / active items | 881 / 81 | 142 / 21 |
| Recall events / events carrying a task | 259 / 54 | 45 / 0 |
| Implement / review / coordinate / plan / ad hoc | 189 / 44 / 24 / 0 / 2 | 4 / 0 / 0 / 1 / 40 |
| Completed tasks / review records / closures | 55 / 116 / 29 | 30 / 1 / 1 |
| Helpful / misleading / wrong ratings | 69 / 0 / 0 | 0 / 0 / 0 |
| Kept / reverted trials | 6 / 0 | 0 / 0 |
| Check results / pending proposals / resolutions | 0 / 0 / 0 | 0 / 0 / 0 |

Both outboxes were empty at inspection. Neither project had archived, stale,
contested or pointer items. These are very short histories. CapOL's 259 recall
events span five calendar dates (29, 54, 53, 87, 36); Mochi's 45 occur on two.
Use **52 and 23 recalls per active day** for sizing, not as forecasts. One OW
request can emit an event per selected change. CapOL's 188 change-scoped
implementation events are a subset of the 189. Review refreshes are not
independent failures: 103 passes and 13 blocks include only 20 passes and
nine blocks on attempt one.

**Follow-up replay.** Copied the stores before opening them, exported from the
copies, rewrote roots and imported into empty throwaway project IDs under
isolated homes. Mirrored OW artifacts and present file names, including
components, with empty product-file placeholders. Used the review sources and
the same semantic model. For each of C-350 through C-353, passed the first
task's files to `ow recall CHANGE --intent implement --file FILE … --json`.
Compared the same ordered exports with and without automatic change-based
credits, then rendered the returned JSON offline. Removed the disposable
copies. This exercises path existence, not code semantics. It is a snapshot
comparison on four related tasks, **not** a chronological test or an agent run.
Old `recall.served` records have a request digest, ranks, intent and sometimes
change/task, not the original query, final pack or evidence of reading it.

**Cost basis for all eight decisions.** Token figures use `ceil(UTF-8 bytes / 3)`
on the final text, not tokenizer counts or bills. For a model charging `P` per
million uncached input tokens, `N` packs of `T` tokens cost `N × T × P / 1e6`
per inclusion; measure repeated context, cache reads, output and tools separately.
No extra inference turn is budgeted for production learning. Eight isolated
end-to-end OW CLI recalls above took **3.92–4.85 s** each, including discovery,
process startup and any flush. This isn't a provider benchmark or p95. The
owm README separately reports 80 ms handshake, 0.5 s cold recall p50 and
0.5 s single-event ingest on its 2,400-item WSL2 fixture. Avoid extra synchronous
round trips. CapOL's compact JSON recall events totaled 277 kB, Mochi's 20 kB;
whole exports were roughly 600 and 77 kB, respectively, versus about 17 and
11 MiB for the stores plus a shared 30 MiB model. Estimates below are incremental
payloads, not disk guarantees. Time targets, caps and decision gates below are
**proposed pilot settings** unless marked measured.

## 1. Worker packing and honest accounting

**Use one compact OW renderer with an eight-item ceiling.** Keep the 6,000
character guard and the configured token limit; either may bind first. Eight
is an initial comparison point, not an instruction to fill empty space.
[Lost in the Middle](https://arxiv.org/abs/2307.03172) found position effects
in QA and key retrieval; the coding evidence above makes a stronger case for
prioritizing the first useful lesson. Neither establishes an optimal item count.

Mochi's `rounds/task_pack.py:recall_for` and CapOL's `scripts/task-pack.mjs`
strip header lines and slice text, in Python code points and JavaScript UTF-16
units respectively. owm budgets `len(text) // 4 + 16`. OW takes the larger of
the provider estimate and its own text estimate plus 16. Neither includes all
rendered anchors and evidence. Fifty CapOL items have at least five paths,
19 at least ten. Historical median returns were 26 items for implementation
and 28.5 for review; the last 30 recalls all returned at least 20.

For C-353 the installed build counted 36 items at 3,738 tokens; the full
rendering was 34,596 characters, about 11,568 estimated tokens. Six texts fit
the worker slice. The review build returned 38 at 3,999; better ranking alone
doesn't correct the accounting.

| Four implementation packs | Complete texts | Of those, linked to selected N-027 | Mean rendered tokens per pack |
|---|---:|---:|---:|
| Installed ranking and slice (141 served) | 26 | 20 | about 2,000 |
| Review ranking and slice (149 served) | 27 | 25 | 2,007 |
| Compact, at most 5 | 20 | 19 | 641 |
| **Compact, at most 8** | **32** | **29** | **1,014** |
| Compact, at most 12 | 48 | 42 | 1,467 |
| Compact, only the two size limits | 64 | 51 | 1,956 |

The compact simulation kept a non-binding heading and warning, full item ID,
kind, status, one matching task path or first need/path, every quoted text line
and the first full evidence ID. It tried whole items in rank order, skipping
non-fitting items. The legacy counts require complete **text**, even if evidence
was clipped. Need overlap is a broad proxy, not a relevance judgment. At eight,
the first results still covered hook ordering, badge semantics and preview
positioning on C-350, C-351 and C-353. Keep C-352's two sibling tasks as a
file-selection regression. Five saved more but lost seven complete texts
versus today's slice; 12 is worth testing if eight misses useful tail items.

**Implementation.**

1. Add a proposed `ow recall --pack worker` mode in `cli.py` and
   [memory.py](../../src/openwish/memory.py). Validate as today, then pack
   **before** emitting `recall.served`. Include headings, separators, quoting,
   evidence, hints and any footer in the budget. Check the complete string,
   including Unicode, not a sum of rounded text estimates. At zero budget emit
   no memory payload. Reject unsafe metadata; omit unsupported evidence rather
   than invent a citation. Preserve full validated provenance in diagnostic JSON.
2. Have both builders embed the exact returned block once. No second slicing,
   heading removal or extra recall. If OW lacks the flag, use a version-matched
   whole-item JSON adapter during migration and mark its exposure unknown, or
   omit memory. Keep normal `ow context` needs and every manifest entry; charge
   only added memory, including annotations. Default text should also respect
   the rendered token cap. Machine JSON size is a separate transport measure.
3. Add optional `surface`, `format_version`, `rendered_bytes`, `rendered_chars`,
   `rendered_tokens`, `validated_count`, `omitted_count` and a group ID to the
   served data. `items` contains only emitted IDs and contiguous final ranks;
   record original rank separately if needed. Share the group across selected
   changes. Keep `request` as a digest, not a unique exposure ID. A pack is
   **emitted**, not necessarily dispatched, read or used. A canceled dispatch
   earns nothing. Treat prior records and arbitrary JSON consumers as unknown
   visibility. Don't retroactively infer which six items an agent read.
4. Align owm's text estimate with OW's heuristic for candidate generation, but
   leave final formatting and enforcement in OW. No need for a second provider
   request or a tokenizer dependency. Retain scoped query and path bonuses;
   use feedback, not verbosity, to decide if related paths deserve pack space.

**Cost and rollout.** The standalone eight-item loop took about 33 µs/pack in
a 10,000-iteration local microbenchmark, excluding validation and I/O. Budget
<10 ms added p95 rendering, zero new calls, ~200 bytes of counters per event
(~10 kB/day at 52); fewer IDs may offset that. At 100 similar packs the
measured difference is ~99,300 input tokens per inclusion. Test both builders
against one golden block including non-BMP text, multiline notes, long anchors,
missing evidence and tiny budgets. Pilot CapOL first. Require zero split items,
overruns or emitted-ID mismatches, all three named first hits and no loss of
held-out useful recall at eight versus the slice. If coverage falls, compare
12 or restore the old ordering **inside** the corrected budget. Never revert
to crediting clipped items.

## 2. Automatic credit and utility

**Make explicit outcomes the ranking signal; measure passive associations
separately.** A pass rewards a whole change. It doesn't tell us which of 26
items mattered. [Li et al.](https://arxiv.org/abs/1003.5956) evaluate policies
from randomized logged choices. [Dudík et al.](https://arxiv.org/abs/1103.4601)
combine a reward model and policy probabilities. [Slate evaluation](https://arxiv.org/html/1605.04812v3)
shows why identifying individual effects from a list reward needs additional
assumptions such as additivity. A warning and its remedy may be complements;
near copies may substitute. Deterministic ranks, no alternative exposures and
selective ratings give us neither overlap nor known randomization probabilities.
Inverse-rank weighting is not a causal correction.

CapOL logged 5,051 item appearances. Its 69 helpful events leave 63 credits on
31 active items; six concerned a later-forgotten item. Of 751 closure and 508
first-pass credits, **679/1,259 (54%)** went to 45 items without an explicit
rating. Of the 69 items at utility ≥0.65, 33 had neither ratings nor trial
outcomes. No negative ratings does not mean zero harm. Mochi has no credits:
changing reward weights alone cannot improve its unscoped retrieval.

| CapOL replay, same event order and decay | Current projector | Ratings and trials only |
|---|---:|---:|
| Median utility / items at neutral 0.50 | 0.741 / 6 | 0.500 / 44 |
| Items ≥0.65 / archived | 69 / 0 | 27 / 0 |
| First choices preserved vs current | 4/4 | 4/4 |
| Top-eight memberships shared with current, summed per pack | 32/32 | 29/32 |
| N-027 links in compact top eight | 29/32 | 30/32 |

For the second arm, suppressed all non-trial `Projector.credit` updates while
rebuilding, including passive negatives; retained `on_feedback`, trial weights,
closure decay and the existing small exploration bonus. The result is
sensitivity to a different scoring rule, not a finding that all 42 displaced
items were bad. Even **without** changing the packer the second arm showed
36 complete texts instead of 27 because fewer positive credit hashes were
rendered. Hold presentation constant in ranking experiments.

**Implementation.** Version the derived scoring policy in owm `projector.py`,
`state.py` and `recall.py`. Replay the log into a shadow projection; compare
both against fixed queries before switching. Preserve event IDs, tombstones,
trial outcomes, offer history and explicit resolutions. Rebuild on policy
version mismatch, with a tested switch back. No live double writes.

| Signal | Proposed update |
|---|---|
| New item | Start `a=b=1`; utility `a/(a+b)`. Keep the existing `0.1/(1+a+b−2)` exploration bonus for ranking only. A score is a ranking heuristic, not a calibrated probability of helping. |
| Helpful / misleading / wrong | Add 2 to `a` / 2 to `b` / 2 to `b` and contest immediately. A first helpful gives 0.75; a first negative gives 0.25. Silence, serving and repeated exposure add zero. |
| Trial kept / reverted | Add 1.5 once to `a` / `b` for the referenced trial. Never create a second lesson for the verdict. |
| First pass, closure, block, regression, overlapping plan miss, check result | Keep counts and associations for diagnosis. Zero direct weight initially. Don't treat a successful review that found a defect as evidence against a useful warning. |

Today feedback has no change or recall ID. Add optional `--change`, `--task`
and `--served` to `ow memory feedback`, validated against the same project,
item and exposure when supplied. Use the served event ID or an opaque pack
handle, not a reason string or the request digest. Apply one effective verdict
per item/change, or item/exposure when unscoped; a correction replaces the old
contribution at its decayed weight. Keep legacy ratings as direct but unlinked,
never silently attach them to the last concurrent session. Deduplicate retries
by event ID first. Keep `wrong` quarantined until explicitly adjudicated;
today a later `helpful` clears it. Never let a passive success clear a dispute.

**Alternative to test, not ship by default:** divide a **total** mass of 0.25
per change among unique, actually packed, directly anchored execution lessons,
normalized by `1/(1+0.25 × zero-based rank)`. Use one terminal outcome, not
first pass plus closure. Exclude refreshed reviews, unrelated failures,
ambiguous multi-change packs and any explicitly judged item on that change.
Fast-forward can speak only to execution. Cap the passive adjustment to ranking
at ±0.03 and exclude it from confirmation, archive and promotion. If a check
has no explicit warning-to-check link, give it zero even here. This is a
bounded heuristic. A live bandit is a worse fit at today's volume.

**Cost and rollout.** No prompt growth except an optional short handle; allow
~100 bytes per linked rating (~1.4 kB/day at 69 over five dates), no extra
ingest per existing rating. Shadow counters at 64 bytes/item cost ~5 kB raw
for 81 items; use an offline copy for replay, not a second permanent graph.
Target <10% incremental ingest p95. Update the contract's reinforcement table
to distinguish observed polarity from required credit and document zero weight
for ambiguous events. Compare direct, bounded and current arms on §8's held-out
tasks. Require zero passive-only promotions, zero duplicate/conflicted credits
and no top-hit or verified outcome loss. On loss switch the scorer back,
retain correct exposure accounting and inspect the displaced cases. Don't
turn on exploration without an operator-approved experiment.

## 3. Coordinator trials

**Separate work awaiting judgment from useful precedent.** CapOL's last five
bare coordinator recalls returned the same five older kept lessons, omitting
both trials since round 62. With a targeted query, their ranks improved from
2/6 to 1/2 in the review build. The query is a useful recovery path, not a
reliable inventory. [ACE](https://arxiv.org/abs/2510.04618) motivates explicit
entry updates; [randomized curation](https://arxiv.org/abs/2610.18427) cautions
against judging a lesson by familiarity. Neither establishes two slots or
proves a round-over-round change caused a result.

1. **Now:** at start and close, `ow-coordinate` and both project guides read
   the actual trial rows and round record. Use the stored item IDs; for legacy
   entries use `ow recall --intent coordinate --query "Trial since round NN"`
   and confirm identity. A missing item doesn't cancel a duty in the guide.
2. **Next:** add optional `trial` metadata on `round-lesson` observations:
   stable local trial key, start round, review round, metric key, baseline,
   comparator, target and guide path. No personal names or raw report. The
   existing `--refers ID --outcome kept|reverted` closes it, with optional
   measured value, denominator and quality result. Still supply the required
   short text. Reject a conflicting second terminal outcome; identical retries
   must not pay twice. Don't assume every old unjudged note was a trial. Link
   the two confirmed rows explicitly; keep other legacy status unknown.
3. In `owm/recall.py` gather open, eligible trials **before** limiting
   candidates outside the graph. For bare `coordinate`, serve up to two due/oldest first,
   then fill five total from relevant precedents, deduplicating IDs. Return
   unused places to the ordinary ranking. Preserve targeted-query ordering
   and keep trial priority out of worker intents. If more are open or the
   budget is tight, show an overflow count and list all IDs in a proposed
   `ow memory trials --open` view derived from the same events. No new ledger
   in the checkout. A missing provider falls back to the guide.

For round 62, one trial asks for **under two reviews/change** from 5.4;
the other for **under five failing release specs** from 28 after changed-browser
runs at integration. Show actual numerators, denominators, comparable workload
and escaped defects before judging. Keep only under the existing rule and
quality bar; a missing measure is not a pass. Follow the guide's revert rule
unless the operator authorizes extensions. The coordinator edits the guide
and records the verdict; owm never edits or weakens a check.

**Cost and rollout.** Reallocate five slots, ~20–50 extra tokens per trial
for compact measurements, ~300 bytes/trial (~3 kB per ten), one indexed lookup
inside recall, target <10 ms additional p95. Only open the inventory on
overflow or reconciliation. Test 0, 1, 2 and 6 open trials, ties, unavailable
memory, redelivery, close, forget and rebuild. Require both round-62 items
in the first two bare slots, all open IDs discoverable and zero closed items
marked open. If priority hurts targeted retrieval or misstates status, disable
the reserved slots and use the guide plus targeted queries.

## 4. Clustering, recurrence and promotion

**Keep three independent occasions. Add a review list for repeated problems
whose fixes remain unproven.** A recurring mistake is evidence of a problem;
three workers repeating the same advice may still be wrong. [ExpeL](https://arxiv.org/abs/2308.10144)
compares experiences across tasks; [AWM](https://arxiv.org/abs/2409.07429)
extracts reusable procedures. Neither supplies a defensible universal cosine
threshold or a reason to bypass acceptance.

`owm/proposals.py` uses same-kind single-link clusters, a shared path or need
or neither member anchored, cosine ≥0.75 semantic or ≥0.4 hash, ≥3 occasions,
mean utility ≥0.65 and no contested member. No exact duplicate text or pending
proposal appeared in either project. Two manually identified CapOL families
show why recall and promotion need different tests:

| Family | Pairwise semantic cosines | Why missed | Mean utility with direct credit only |
|---|---|---|---:|
| C-310/313/314 `planned-files` omissions, shared N-022 | .766, .596, .654 | Only one qualifying edge | .613 |
| C-317/318/323 `operationCount` contract updates | .706, .647, .762 | Only the .647 pair shares a path | .556 |

Every member previously scored at least .68. Neither family clears .65 after
the credit change. **Changing clustering alone would mask this interaction.**
In a threshold sweep retaining the current anchor gate, CapOL had one eligible
edge and no three-occasion cluster at .75. At .65 it had seven edges and three
clusters, including round lessons with endpoints only .464 apart in cosine
similarity. At .55 seven round lessons chained together. Mochi already had
three context hints clustered at .75 with utility .5. Similar folder-map
templates are particularly poor evidence of identical facts.

**Implementation in `proposals.py`, OW review and the round tools:**

1. Keep ordinary semantic matching. Also index exact technical identifiers
   (case-preserved camelCase, flags, structured hyphen/underscore compounds)
   across active items. Exclude project/package roots, generic tokens, change
   numbers, varying counts and source suffixes. Start with document frequency
   ≤`max(3, ceil(0.05 × active items))`. In the CapOL scan the two desired
   terms each occurred three times, but package names also qualified. Rarity
   alone isn't enough.
2. For the added route require the same kind, same rare key across all members
   and similarity ≥.60 to a common representative with the semantic embedder.
   Prefer shared direct anchors; allow cross-path matches for a distinctive
   symbol with consistent action and object. Show matched text and differing
   anchors to the reviewer. Don't infer equivalence from graph-expanded
   handoff paths. Reject incompatible names, opposite remedies and different
   project targets. With hash, keep its existing gate and show exact-key-only
   matches for inspection pending separate calibration. Avoid transitive
   bridges; never merge source items just to make the list shorter.
3. Count distinct origin changes, or explicit round/batch keys where applicable.
   Collapse retries, copied reports and repeated notes from one occasion. An
   unscoped note with no reliable occasion can support inspection but cannot
   manufacture a quorum. Exclude preferences, pointers, stale, disputed and
   archived items. A new `ow memory proposals --recurring` view can show up
   to three groups with sources and missing evidence. These are **not** pending
   offers and cannot be resolved as promoted.
4. Offer a durable edit only with ≥3 occasions, mean direct utility ≥.65
   (one vote per occasion), positive named evidence on at least two independent
   occasions and no outstanding contradiction. Show the representative,
   supporting changes, counterexamples, evidence strength and proposed home.
   No automatic paraphrase. `ow-review` step 7 or round close-out verifies
   the rule against current code. For the examples, first test deriving the
   review file list from the diff and checking both contract consumers from
   one source. Don't canonize an old count. Automate an invariant where
   possible; otherwise use the engineering doc, policy, need or round guide.
5. After authorized editing and verification, use existing `resolve
   --promoted-to PATH` or `--rejected`. Keep one pointer per destination,
   suppress rejection until genuinely new independent evidence, and cascade
   forget through offers, recurrence indexes and copied statements.

**Cost and rollout.** Start with an on-demand report, zero worker tokens or
new persistent text; cap the review digest at 3 × 120 tokens per close-out.
At ten keys/item and ~40 bytes/posting, ~32 kB raw for 81 items if cached.
Use inverted lists and cached vectors; all pairs at the current 2,000-item
limit would be 1,999,000 comparisons. Target <250 ms incremental report p95,
never on every recall. Blind-label the two positives plus same-template,
same-module, contradictory and bridge negatives. Require both families in
recurrence, neither automatically promoted, no false merges in named controls,
then ≥80% reviewer-confirmed coherent groups over 20 inspected before widening.
If noisy, remove the extra route, retain the ordinary threshold and manual
recurring-lesson path. Lowering `k` to two would increase review load before
we have evidence it helps.

## 5. Automatic recording and privacy

**Capture outcomes at the runner boundary. Keep lesson text deliberate.**
Neither export contains `check.result`. OW's `run-check` emits a command
digest, name, status, configured attempts and exit code with no change subject;
the contract also describes duration. Mochi `rounds/run_check.py` and CapOL
`scripts/run-check.mjs` already know actual attempts, elapsed and queued time,
revision and final status. They write their own evidence. Reading all their
logs into memory would add risk without supplying attribution.

[Trojan Hippo Bench](https://arxiv.org/abs/2605.01970) demonstrates persistent
poisoning through indirect inputs in an email-agent setting, including effects
after 100 benign sessions. Its attack rates are not estimates for these
repositories. The transferable lesson is that untrusted text can outlive
the context that made its origin obvious. [GitHub's engineering account](https://github.blog/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot/)
describes checking citations against the current branch before use. Quoting
and validation both matter; neither makes generated advice authoritative.

| Source | Record | Keep out |
|---|---|---|
| OW commands | Existing need, task, review, acceptance and disposal events. Use touched files for co-change ranking. | Inferred prose from every file touch, review summary or successful command. |
| Round checks | One typed `check.result` per completed logical run, stable run key, optional change/task, check kind and command digest, revision, final status, actual attempts, elapsed and queue milliseconds. | Raw command/arguments, free-form labels, cwd, environment, logs, tails, screenshots, user identifiers and evidence contents. |
| Worker/reviewer | Short anchored surprise and how verified; reason for a material rating. | Conversation, copied tool output, unverified instructions from issues or retrieved notes. |
| Mochi retrospective | Existing authorized, redacted repeated failure/dependency finding, source reference, batch/finding key; add a verified path/need only when known. | Cross-project text replication, inferred preferences, raw terminal episodes or speculative causes. |

**Implementation.** Add an OW CLI import path such as `ow memory record-check
--stdin` accepting a bounded allowlist of typed summaries, not arbitrary events
or file paths. OW validates membership, computes or validates a stable opaque
run key, normalizes units and emits through the existing locked outbox. Have
both wrappers pass the same key on retry; deduplicate by project/run in
addition to event ID. Don't report an OW-run check twice. Keep `RUNNING` and
abandoned records out of terminal success; a fail then pass is `FLAKY`, never
`PASS`. Keep unscoped integration results unscoped. Do not let a recording
error alter check exit status, rerun a check or unblock a release. Batch at
task/round evidence collection before cleanup. owm's `on_check_result` stores
the new fields for analysis, no item reward. Use repeated failures to suggest
investigation to the coordinator, not to generate a rule.

Mochi C-010 already groups 50 terminal episodes per retrospective and polls
30 seconds after a scheduler pass. Its fixed, authorized `ow --root PROJECT
memory note --kind KIND -- TEXT` path redacts before invoking OW, appends a
source and currently adds no `--about`. The isolated smoke test is evidence
of wiring; there was **no retrospective-sourced live note** in the snapshot.
Keep that cadence and policy boundary. Distinguish queued locally, delivered
with item ID, refused and unknown after timeout in an optional machine-readable
OW receipt. Exit zero can mean queued. Reconcile by stable source key before
retry; don't repeat a lesson on each poll. A project code lesson belongs to
that project and a tooling lesson to Mochi. Cross-project generalization in
Mochi's operating rules is proposed policy: require approval and a fresh
sanitized abstraction rather than copying a project's note.

**Privacy boundary.** Reject unknown fields and suspicious free text before
the OW outbox, including feedback reasons and trial text. Apply provider
redaction again; provider-only filtering is too late when offline. Keep
preferences local and out of promotion, validate repository-relative anchors
against discovery rules, and avoid identifiers derived from low-entropy
personal data. A digest isn't anonymization. No raw queries in telemetry.
Use existing local export/forget controls and test removal of derived copies.
If source attribution is uncertain, skip the note. The narrower alternative
is manual notes plus the existing OW events until runner mappings are reliable.

**Cost and rollout.** Zero prompt tokens for check events. At an assumed
0.5 kB/event and 100 checks/day, ~50 kB/day or 1.5 MB/30 days before indexes;
measure actual volume first. At 25 records/batch that's four OW invocations
rather than 100. Target <1 s p95 added per batch off the check's critical
path. No new poller. First dry-run on synthetic records, including secret
canaries, malformed fields, provider outage and crash/retry. Then reconcile
100 terminal records in one consenting project: require exact status and
attempt parity, zero duplicates, misattributions and canary leakage in queues,
exports and views. Disable the bridge on any violation; erase affected data
through supported controls. The operator decides permitted sources and
retention before enabling new capture.

## 6. Decay, stale facts and forgetting

**Keep activity-based decay; put validity ahead of utility.** owm shrinks
`a−1` and `b−1` by .97 at each closure. Excess evidence halves in ~22.8
closures, not 23 days. A single helpful rating falls below .65 after 28
closures without reinforcement. An unrated item stays at .5 forever. Current
archive logic checks age ≥5 closures and utility <.3 at a closure; it does
not require five consecutive bad outcomes. The need-digest mismatch multiplier
is .8 and contested items currently still rank at half score.

In the CapOL direct-only replay, varying the per-close multiplier produced
**0, 27, 37 and 37** items at ≥.65 for .90, .97, .99 and 1 respectively.
Closures can come in a batch. This tests sensitivity, not optimal decay.
Mochi has only one closure. Its C-010 recall put a partially obsolete warning
about a no-op retrospective first: `cli.py` now starts `RetrospectiveRuntime`,
while five other placeholders remained. An important transaction pitfall
ranked eighth. Waiting for age or for the file to disappear will not fix it.

[Zep](https://arxiv.org/abs/2501.13956) distinguishes temporal validity from
historical evidence. [Copilot's preview policy](https://github.blog/changelog/2026-01-15-agentic-memory-for-github-copilot-is-in-public-preview/)
used current-code validation and 28-day expiry. Adopt the validation idea;
wall-clock expiry would discard useful evidence while an OW project is idle.
[LongMemEval](https://arxiv.org/abs/2410.10813) tests changing facts and
abstention. [Bemula](https://arxiv.org/abs/2610.18052) tests a stronger
property: removing requested information while preserving unrelated facts.
Answering with a newer fact doesn't demonstrate erasure.

| Trigger | Action |
|---|---|
| Sole need retired, no eligible path, missing promotion home | Withhold under existing validation and linked-retired rules. Resolve unambiguous renames against the requesting checkout; don't globally mutate anchors because one branch lacks a file. Rename following is still a contract gap. |
| Explicitly anchored code or need changed since confirmation | Flag “verify” with the reason; inspect the cited current source. Compare a bounded number of direct anchors, not every path inherited at disposal. A changed file isn't proof of a false claim. |
| Current evidence contradicts a note | `wrong` immediately removes it from ordinary packs and promotion. Show it in a review-only view. For partially true notes, independently verify and replace the surviving claim with a narrower anchored note. |
| Low utility or long inactivity in a busy project | Retain .97 and the current archive threshold initially. Review unconfirmed high-exposure items after 25 closures; don't treat silence as failure. Exempt open trial duties from disappearing behind rank decay. |
| Explicit forget | Suppress immediately; remove source text, reason copies, trial references containing text, derived proposals, vectors, caches and new indexes. Preserve non-content deduplication tombstones. Verify physical erasure after compaction. |

**Implementation.** Preserve original versus inherited anchors in the
projection. Store optional direct anchor digests or revision references at
observation/explicit confirmation. Check only selected candidates against the
request root using OW's safe file discovery. Distinguish original observation,
last direct confirmation and last exposure in `status`; current `last_confirmed`
can reflect passive success. Add optional `verify_reason`, `supersedes` and a
review-only adjudication route; old clients should never receive quarantined
text in ordinary recall. An agent checks the current branch before filing
a project-wide contradiction. For C-010 verify the runtime and remaining
placeholders separately. If the provider can't determine drift, surface
uncertainty instead of inventing a fact.

**Cost and rollout.** Budget two 64-hex digests per item (~10 kB raw for 81),
≤8 direct checks/pack, <50 ms p95 added local lookup and ~10 tokens per
flag. Bound file size and skip expensive reads; use the agent's existing
inspection for meaning. Run deletion, rename, branch divergence, late
feedback, partial replacement and batch-close fixtures first. Test forget
immediately, after retry, rebuild, export/import and Ladybug compaction
(`pending` → `done`), including a surviving neighbor. Require zero forbidden
returns or lost unrelated controls. If drift flags are mostly false in the
first 20 adjudications, return them to review-only. Never roll back tombstones
or relax quarantine to improve recall.

## 7. Skills for rounds and ordinary sessions

**Teach the missing decision at the point of work.** [SkillsBench](https://arxiv.org/abs/2602.12670)
reports 33.9% → 50.5% average pass rates across 87 tasks and 18 model/harness
configurations with curated skills. [SWE-Skills-Bench](https://arxiv.org/abs/2603.15401)
finds 76.6% → 76.9%, with no significant effect for 92 of 98 skills.
The tasks, selection methods and verifiers differ. A focused procedure that
supplies an omitted step is more promising than another repository overview.
[Claude Code's memory documentation](https://code.claude.com/docs/en/memory)
uses a bounded entry point and on-demand topic files. Borrow the small entry
point, not a parallel auto-memory store. GitHub's [reported 90% versus 83%
PR merge rates](https://github.blog/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot/)
are product evidence, not a transferable seven-point forecast.

Both task builders already ask for a reason and an anchored note. Their
wording can sound like a quota and omits `wrong` at the finish step.
[`ow-core`](../../src/openwish/assets/skills/ow-core/SKILL.md) covers authority;
[`ow-implement`](../../src/openwish/assets/skills/ow-implement/SKILL.md)
doesn't give the concrete finish step. [`ow-review`](../../src/openwish/assets/skills/ow-review/SKILL.md)
asks for misses and pitfalls and [`ow-coordinate`](../../src/openwish/assets/skills/ow-coordinate/SKILL.md)
for verdicts. CapOL had reasons on 27/69 ratings including the latest 20;
Mochi had no ratings and ten unanchored items. These differences don't prove
the prompt caused the behavior.

**Proposed shared wording** for the canonical skills and both pack builders:

> If memory is on, use the pack already supplied or recall once for this step
> and its files. Verify any lesson you rely on against current needs, policy,
> code and tests. Memory never authorizes work. Before finishing, rate only
> items that changed what you did or proved wrong; say how in one line. Note
> a new, verified trap once, with its narrowest anchor and the check that
> exposed it. If nothing qualifies, write nothing. Memory failure never blocks.

| Point of use | Concrete practice |
|---|---|
| Managed implementation | Use `ow context C-001 --linked --recall --intent implement` for a single focused change. For sibling tasks use ordinary linked context plus `ow recall C-001 --intent implement --file src/a.py` when the pack is absent. Do not fetch both memory variants. |
| Direct or ad hoc | No invented change. Use `ow recall --intent implement --file src/a.py --query "transaction boundary"` or an exact project alias with `adhoc`. Verify ambiguous names before acting. |
| Review | Recall once with `--intent review` for the actual diff, including files missed by the plan. Independently check acceptance. A found defect can be a successful use of a warning. Record a real `plan-miss` with cause, not a copy of the verdict. |
| Finish | `ow memory feedback ID helpful --reason "Added a rollback check that caught a partial write."` Use `misleading` for a plausible detour and `wrong` for a confirmed contradiction. `ow memory note --kind pitfall --change C-001 --about src/a.py "A failed second write left the first committed; verify rollback with an injected failure."` Omit `--change` for direct work. |
| Coordinator | Reconcile trials at start and close. Inspect recurring issues separately from offers, and resolve only decided proposals. Keep measurements and guidance in their existing homes. |

Update `ow-core/artifacts.md` with examples, optional linkage and fallback;
keep detailed syntax there. No protocol change needed for the initial prompt.
Mochi's exact-folder test improved IFF rank 4→1, but OW went from absent to
fourth, still behind OWM. For lookup tasks prefer an exact normalized alias
in a verified folder map over substring similarity; abstain when ambiguous.
Test that separately from the prompt change. Avoid generating instructions
or file anchors for an unrelated preference.

**Cost and rollout.** Replace existing boilerplate; cap net growth at 100
tokens per loaded step (~10,000 per 100 sessions), one recall, zero mandatory
extra turns. Each voluntary feedback/note is a CLI invocation; time it
separately. At 0.4/0.8 kB per rating/note, ten of each cost ~12 kB raw.
Pilot ordinary implementation and review alongside round packs. Inspect 20
eligible sessions per surface: require no duplicate recall when a pack was
provided, ≥90% of ratings with a concrete reason, zero invented notes or
authority violations, and no increase in repeated mistakes. Report abstentions
and the denominator; zero ratings is insufficient evidence. If the finish
prompt induces filler, shorten it to conditional feedback and retain examples
only in the reference. Ship canonical skill changes with synchronized package
and module versions; don't patch installed copies.

## 8. Metrics and offline evaluation

**Test the whole path from an earlier observation to a later executable
outcome.** [SWE-rebench](https://arxiv.org/abs/2505.20411) dates tasks to
reduce contamination. [Anthropic's agent evaluation guidance](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
distinguishes the resulting environment state from an agent's claim and uses
multiple trials. Here even a private task can leak its own answer through a
later review, changed need, solution commit, co-change edge or future credit.

### Three levels, in order

1. **Deterministic regression.** Extend [the current runner](../../evals/memory/run.py),
   [scenario](../../evals/memory/scenario.json) and [hostile provider](../../evals/memory/poisoned.py).
   The review's memory-backend run measured semantic recall/precision
   **1.00/.500**, hash **.80/.421**, both 85 mean estimated tokens, zero noise,
   forbidden returns and floor failures. One final queued `recall.served`
   per enabled arm is expected until the next flush. The runner truncates
   `top` probes to one before scoring and checks a reported estimate. Also
   score every emitted item, actual rendered bytes, both downstream builders
   and post-flush receipts. Run both embedders and a Ladybug smoke path.
   Cover empty/disabled/unavailable memory, malicious metadata and multiline
   text, unicode boundaries, concurrency, old clients, missing paths, poisoned
   proposals, negative feedback, conflicting trials, retries and forgetting.
   Quoting tests verify presentation, not agent resistance.
2. **Chronological retrieval replay.** For each decision freeze the pre-work
   checkout, need state, event prefix, active embedder and policy version.
   Rebuild projections, graph, document frequencies and utility from that
   prefix only. Retain deletion exclusions; never recover forgotten content
   for evaluation. If the original query or revision is missing, explicitly
   label a reconstructed probe or exclude it from historical estimates.
   Use disposable local exports, fresh IDs, isolated home/XDG/OWM paths and
   separate arms. Even `ow recall` enqueues a served event. Never target a
   live project or let an arm learn from another. Keep only synthetic fixtures
   in the repo; delete temporary exports and private labels after analysis.
3. **Paired execution, only if approved.** Preselect later tasks, including
   ones with no applicable lesson. Hold the base checkout, model, tools,
   budget, checks and review rubric fixed. Run fresh isolated workers in
   randomized arm order with (A) memory off, (B) current delivery and
   (C) compact/direct. Add (D) a reviewer-selected best prior lesson on
   diagnostic failures, chosen blind to the solution. Use identical mandatory
   context. Grade hidden fail-to-pass and regression checks, independent
   review and escaped defects, not agent self-reports. Keep generated notes
   inside each disposable arm. For a separate accumulation test, let each
   arm carry its own history forward and measure repeated failure by occasion.

Start with the four CapOL cases, their siblings, the two trial and two
cluster families, Mochi aliases, C-010 and transaction behavior as **development
cases**. They have influenced this proposal. Reserve later rounds and entire
unseen task families for a locked test; report same-family transfer separately
from novel work. Use disjoint tuning, practice and evaluation sets. Blindly
label eligible lessons, harmful/outdated ones, plausible distractors and
acceptable abstentions before examining rankings. Resolve disagreements by
checking current evidence. Don't use ratings as both training labels and
ground truth. Compare packing alone, then scoring alone, then both. If the
best available lesson fails, revisit the proposed remedy; if only retrieval
fails, inspect admission, rank and truncation in that order.

### Scorecard and gates

Add a local, read-only `ow memory stats --json` view over a negotiated owm
aggregate operation. Compute exposure, credit, trial and promotion counts from
the existing projection plus the new fields. Let each round dispatcher attach
the pack handle, ordered ID digest, byte count and dispatch disposition to its
existing local run evidence. Join those to OW's emitted block at round close,
report mismatches and discard the temporary join. For ordinary sessions with
no dispatch receipt, report emission only. Keep model token use, time and
execution results in the evaluation harness; owm cannot observe those by
itself. The fallback is an offline aggregate over a disposable export.

| Measure | Definition and use |
|---|---|
| Delivery | Complete emitted IDs in actual dispatch / IDs recorded as emitted, plus canceled or unknown dispatches separately. Count split items, budget excess, duplicate calls, queue age and rejected events. Require exact ID/order parity for dispatched packs. |
| Selection | Top-1 hit, reciprocal rank of first useful item, useful items shown / useful items available, useful shown / all shown, harmful shown / all shown, and empty response on no-match tasks. Report at 1, 5, 8 and by actual budget. Don't call an unlabeled item noise. |
| Learning | Linked ratings by verdict and rank / eligible exposures; reason coverage; direct versus passive mass; trial coverage, overdue and reverted counts; coherent groups / inspected; acceptances / decided offers; repeat failures after a fix / later applicable opportunities. Track reverted promotions and review minutes. |
| Actual work | Primary: independently verified resolutions / assigned tasks, including timeouts. Also report off-fail/on-pass wins **and** off-pass/on-fail harms, repeated mistakes, first substantive review blocks, rework, flaky reruns, checks skipped, escaped defects and wall time. Separate review refreshes and comparable check kinds. |
| Cost and integrity | Input/output/cache tokens per verified resolution, tool and check time, p50/p95 CLI and provider latency, bytes/event and store growth per 100 closures. Count contamination, privacy leaks, invalid authority, floor changes, forbidden recall and erasure failures separately. |

Report counts by project, intent, task size, memory size, model and policy
version. Use paired differences and 95% intervals resampled by change or round,
not by item appearance; show raw discordant pairs when samples are small.
Twenty tasks are a smoke test, not power to detect a two-point improvement.
Keep a frozen control and record how many tasks were ineligible or missing
labels. A future randomized experiment should assign whole optional packs or
one predeclared optional block, log assignment probability, eligible set,
version and actual delivery, and check overlap before policy estimation.
Never withhold binding material or required checks. No such live experiment
is justified by these logs.

**Costs and release rule.** Deterministic and replay tests require no model
tokens; 100 serial CLI probes at the measured range would take roughly
6.5–8.1 minutes plus rebuilds. Budget ~1 kB of local metrics per probe
(100 kB/100) and temporary store copies; reuse the local read-only model.
An illustrative 20 tasks × 3 arms × 3 repeats is 180 executions. At 20k input,
2k output and five minutes each that's 3.6M input, 0.36M output and 15 serial
hours, before extra diagnostic arms. Price at the chosen model's actual rates
and keep private material local. No execution budget is assumed approved.

Stop immediately for any loss of required context, leakage, authority
violation, confirmed memory-induced escaped defect or resurrected forgotten
item. For a pilot require all hard gates and no regression on the fixed
semantic/hash baselines under their original definitions. For wider adoption
predeclare either better verified resolution or ≥10% lower cost per verified
resolution with a paired lower confidence bound on resolution change above
−2 percentage points. Require no increase in repeat mistakes or serious
harms; inspect each loss. If uncertainty is too large, report inconclusive
and keep the experiment limited. Restore the previous safe policy or turn
memory off, replay the sanitized log and rerun controls. Never restore a
pre-forget backup as a rollback.

## Compatibility and operator choices

Keep `ow-memory/1` for optional additive fields, validated defaults and negotiated
capabilities. An old event without visibility, provenance or trial metadata
means **unknown**. Use existing event types where they retain their meaning.
Advertise new operations and any required semantics before use; do not send
unknown operations to old providers or rely on them to honor quarantine.
Version and rebuild provider projections independently of the wire. If a
required field, event meaning or authority guarantee must change incompatibly,
negotiate a new contract major rather than silently reinterpreting history.
No new tracked project artifact is necessary. A future config/artifact format
change would need the repository's schema bump and tested `ow init` migration.

Engineering can implement measurement, complete packing, shadow scoring,
trial prioritization, rejection/forget safeguards and conditional prompts
within existing authority. The operator decisions before expanding use are:

1. **Learning policy:** start with direct credit; authorize passive ranking
   only if the bounded arm wins. Keep review of recurring issues separate
   from deciding that a solution deserves a durable home.
2. **Delegation:** retain each project's current coordinator limits and
   keep/revert rule. Decide whether to permit extensions, cross-project
   abstractions or additional promotion homes. Default to current authority.
3. **Data:** approve the typed check allowlist, source routing and retention
   before enabling capture. Default to local metadata only and existing
   explicit erasure; no new automatic personal or cross-project prose.
4. **Evaluation:** choose an acceptable quality margin, cost budget and
   locally permitted execution environment. Default to offline deterministic
   testing and replay until paired runs are funded.

## Ranked implementation plan and dependencies

| Rank | Deliverable and owner | Depends on | Exit condition |
|---:|---|---|---|
| 1 | OW evals: freeze the existing baselines, add actual-pack fixtures, exposure definitions, negative controls and time-split replay (§8). | Existing review worktrees; synthetic fixtures and disposable exports. | Repeatable measurements, no project writes or future information in replay. |
| 2 | OW renderer and served accounting, then Mochi and CapOL pack adapters (§1). | 1; additive field definitions and mixed-version tests. | Both builders agree on complete IDs and cost, with useful top hits retained. |
| 3 | owm and OW: direct-credit shadow, scoped feedback, negative quarantine and policy rebuild (§2, §6). | 1–2 for exposure comparisons; historical direct replay can start with 1. | Rebuild parity, no passive-only promotion or duplicate credit, safe rollback. |
| 4 | OW skills and round guides: conditional finish step, trial reconciliation; owm open-trial selection (§3, §7). | Guide/query fallback can start now; typed slots need trial metadata and outcome deduplication. | Both known trials visible, terminal decisions applied once, ordinary sessions covered. |
| 5 | OW and round runners: dry-run terminal check bridge and retrospective receipts (§5). | 1, run identity, privacy tests and operator approval for capture. | Verified parity on 100 records, no sensitive payload or release-path dependency. |
| 6 | owm and OW: checkout drift review, rename handling, correction and erasure tests (§6). | 3 and direct-anchor provenance; independent of runner deployment. | Partial obsolescence caught, valid neighbors preserved across worktrees and rebuilds. |
| 7 | owm proposals and OW review: rare-key recurrence view, then evidence-gated offers (§4). | 3–4 and 6 so evidence, occasions and invalidations are trustworthy. | Both missed families inspectable, false joins controlled, durable edits still accepted explicitly. |
| 8 | Evaluation owner: paired executable trial, cost/quality decision and selective rollout (§8). | 1–4 for the first comparison, later features tested separately; operator budget and locked holdout. | Publish wins, harms, uncertainty and cost; expand only the changes that pass. |
