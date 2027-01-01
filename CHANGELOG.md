# Changelog

Release notes for OpenWish, newest first. Update this file for every release.

## Unreleased

- `ow outdated --since REV` lists the memory notes and guide passages a change may have made
  untrue, for consolidation or for a tool that asks a model. Notes need a provider with
  the `affected` capability.
- `ow memory feedback ID outdated` archives a note that was right until the product changed.
- A command that checks several reviews reads each product file once, not once per review.

## v1.0.0rc18

Guidance learned from coordinated rounds, and lessons that keep their history when merged.

- **Fresh reader** (`ow-review`): a session that wrote none of it reads a plan, design or
  brief before a wrong direction gets expensive.
- **Design for cost** (`ow-align`), **Diagnose before retrying** (`ow-implement`) and
  **Writing instructions** (`ow-coordinate`) are new; planning now traces what a plan rests
  on, tests start from states the product builds, and efficiency is stated as a property,
  not a number.
- A coordinator may make small obvious edits itself; anyone may object to an instruction
  with evidence; lessons are sorted by cause, and a cause that returned despite a note
  needs a design or a check.
- `ow memory feedback ID merged --into NEWER` archives a lesson that a newer one now says.
  It used to be rated `wrong`, which kept a recurring lesson from ever being proposed for
  promotion. Needs a provider that knows the verdict (owm 0.2.6 or later).
- Recall shows notes from a library shared between projects, when the provider has one.
- The artifact reference named three different schema versions; two evals shared an ID.
- The guidance limit rises from 13,100 to 14,600 words (largest file 2,400 to 2,600).
- Five new evals (41-45) with small seeded projects, so an agent has to find the facts itself.
  In two runs each on Codex, answers met 60 of 64 assertions with these guides and 36 of 64
  with rc17's. The assertions were written for these rules; ten older evals showed no loss.

## v1.0.0rc17

Workers get whole memory lessons in a compact pack, and memory delivery holds up
under parallel commands. (The v1.0.0rc15 and rc16 tags failed a Python 3.14 test and were
never published; rc17 carries the same changes.)

- Added `ow recall --pack worker` for compact, whole-item memory blocks. Text recall
  budgets the rendered block and records emitted items and size in `recall.served`.
- Focused single-change recall on the open tasks that match explicit files.
- Serialized shared-outbox delivery on POSIX and retained batches for retry when
  providers return incomplete acknowledgements.

## v1.0.0rc14

A memory note names the item it created, and a note the provider refuses fails.

### Added

- `ow memory note` prints the new item's ID when the provider's `ingest` reply names
  it (optional `items` field in the memory contract), so a round lesson's outcome can
  refer to it at once. Recall ranks a fresh lesson low, and searching for its ID
  had led to duplicate lessons.

### Fixed

- `ow memory note`, `feedback` and `resolve` fail with the provider's reason when it
  rejects the event, instead of printing "Recorded".

## v1.0.0rc13

Memory finds the lessons a change needs by meaning, and coordinated rounds can
record which lessons on trial held.

### Changed

- A bare `ow context --recall` or `ow recall` now sends the selected changes' and
  open tasks' titles (or the selected needs' titles) as the query, so the provider
  can match lessons by meaning instead of by anchors alone.

### Added

- `ow memory note --kind round-lesson --refers ID --outcome kept|reverted` records
  the trial result of an earlier round lesson, which the provider credits or debits
  instead of storing a new lesson. `ow-coordinate` points to it.

### Fixed

- The repository tests disable commit signing in their throwaway repositories, so
  the suite no longer waits on a signing prompt where signing is on by default.

## v1.0.0rc12

Memory works in coordinated rounds: parallel worktrees share it safely, and recall
costs about a second in a large repository.

### Fixed

- Parallel worktrees of a project with memory on no longer corrupt its outbox: queuing
  holds a file lock, so concurrent sessions never overwrite each other's events, and
  each checkout keeps its own record of the needs and change statuses it last sent, so
  one branch never reports another's new need as retired or flips its change statuses
  (which a provider reads as review regressions). `ow context` records a new
  checkout's state before its first change.
- `ow context --recall` and `ow recall` build the repository snapshot once instead of
  three times, which roughly halves the time memory adds in large repositories.

### Changed

- With memory on, `ow context` without `--recall` prints a one-line reminder, and
  `ow-core` keys its memory rule to it instead of to `config.json`.

## v1.0.0rc11

Memory can be paused and resumed without losing it, removed with its data, and set up
with `uv tool install ow-memory-manager` alone.

### Changed

- Artifact schema 9: `memory.enabled`. `ow memory disable` now sets it to `false` and
  keeps the settings, so `ow memory enable` resumes the same memory, project ID,
  scope and budget; before, disabling deleted the settings and enabling again started
  an empty memory. `ow init` migrates schema 8 with a version bump; settings without
  `enabled` stay on, and existing reviews stay fresh.
- `ow memory enable` without `--provider`, `--scope` or `--budget` keeps the current
  values instead of resetting them to the defaults.

- With no command mapped, the reference provider name `owm` resolves to an `owm`
  executable on `PATH` (absolute entries outside the project only), so
  `uv tool install ow-memory-manager` is enough. Other provider names still need a
  mapping. `ow memory enable` shows the provider command it found, or how to install
  owm, and the "no command is mapped" warning gives the install command for `owm`.

### Added

- `ow memory remove --yes` erases the project's memory in the provider, then deletes
  the settings and the local outbox; if the provider cannot erase, nothing changes.
  `--keep-data` deletes only the settings, for a fork that wants a fresh memory.

## v1.0.0rc10

Projects can learn from use through an optional, separate memory provider.

### Added

- Artifact schema 8: an optional `memory` opt-in in `config.json`; `ow init`
  migrates schema 7 projects with a version bump, and existing reviews stay fresh.
- `ow memory enable | disable | note | feedback | forget | proposals | resolve |
  export | status`. Provider names map to commands per user, never from the
  repository.
- OW queues outcome events (need snapshots, status changes, completed tasks, check
  results, reviews with attempt counts, closure, disposal) outside the repository and
  delivers them after each command; failures only warn.
- `ow context --recall [QUERY] --intent I` and `ow recall` add validated, budgeted
  memory after the needs, labeled not binding; hints may reorder the retrieval
  manifest but never remove from it. `ow status` counts pending lesson proposals.
- `ow-core` gains a Memory section; `ow-review` and `ow-coordinate` note plan misses,
  pitfalls and round lessons when memory is on.
- `docs/memory-contract.md` documents the `ow-memory/1` wire format.
- `evals/memory/run.py` compares memory off, a real provider and a poisoned one on a
  scripted history, and fails on any breach of the needs-first floor.

### Changed

- The shipped-guidance word ceiling rises from 12,800 to 13,100 for the memory rule
  and commands: memory is opt-in, and its precedence rule must reach every agent of a
  project that turns it on.

## v1.0.0rc9

From the game project's round 60 (12 changes, 124 sessions, over 22 hours): nine
corrections came from the directing session spotting stalls, related data changes
integrated one by one, and rounds repeated their slips because nothing carried a
measured lesson forward.

### Changed

- `ow-coordinate`: a check failing three times, a review blocking twice, a change
  outgrowing its plan or an hour without integration goes to whoever directs the
  round instead of repeating; progress reports never pause the round; a
  contradiction the rules' own sections settle is not a question.
- `ow-coordinate`: changes that overlap only in generated or data files may
  integrate together, regenerated and checked once.
- `ow-coordinate`: a new step learns from each round: measure where time went,
  change round guidance or tooling for the largest avoidable cost, and keep the
  lesson only when the next round's measure moved and no defect escaped.
- `prerelease` preset: a changed rule applies from the start; carrying in-progress
  state across it waits for release with other stored-data upgrades.

## v1.0.0rc8

### Added

- Add an optional factory integration guide for scoped memory, traceable
  verification, and promotion of learned improvements.
- Export a fresh review for a committed candidate with `ow factory-handoff` and
  record external policy acceptance with `ow close --by factory --decision`. Both
  require `"factory_closure": true` in `openwish/config.json`; it is off by default.
  Schema 7 adds factory closure provenance. Run `ow init` to upgrade existing projects.

### Changed

- `ow-review` Bounded correction: a design-level blocker (a missing state, lock, event
  order or failure path) sends the task straight back to re-planning instead of a
  correction; two blocked re-reviews still bound other findings. From the game
  project, where patching hard persistence tasks took three or four review rounds.

## v1.0.0rc7

From the game project's one-game refactor (2026-11-18/19): its needs and rule docs
kept designs the refactor replaced, values awaited approval tags, and the same
action had a separate path per map. Its fixes stay general: game-specific rules
became a preset instead of OW defaults.

### Added

- **Presets** (`ow-core`, Presets and overrides): a project tailors OW only at named
  defaults (`stage`, `calibration`, `verification`). `presets` in
  `openwish/config.json` selects presets shipped beside `ow-core`, and `ow context`
  lists them. A policy section may replace a listed default by opening with
  ``Overrides: `name` ``; `ow check` rejects unknown presets, two presets replacing
  one default, and policy overrides of anything else. Current needs, independent
  review, human authority over intent, one home per fact and honest reports hold in
  every project.
- `prerelease` preset: the stage rule that rc.6 kept in `ow-core`. Before release,
  the policy's waiting qualities are observations and credible failures narrow to
  ordinary use and authority.
- `game-balance` preset: agents set and retune tunable values without approval, tags
  or questions, report them in a line, and check each against comparable values so it
  makes sense in play. Needs, rule meaning, core design and scope stay human.
- Evals 35 and 36: the game-balance preset applied, and the human-approval default
  kept without it.

### Changed

- **Tests run by what changed** (game project, 2026-11-26): Strategic verification in
  `ow-plan` runs the tests of the touched files, using a related-tests mode where the
  runner has one, and widens to a module or suite only for shared code, setup,
  configuration, dependencies or a public contract. Checks scale with a change's
  risk (a wording fix gets no permanent test), cover distinct scenarios rather than
  permutations, run once after batched edits, rerun only failed cases and stop when
  the acceptance and required gates pass.
- **Blockers stay failures** (`ow-review`): a missing test blocks only when the
  acceptance names it. A blocker names one focused check, not a settling procedure.
  Runs are judged by their recorded status, and an error line in a passing run's log
  is an observation. A stale review records again with the latest run and reviews
  only what changed. `ow-core` evidence reruns only what is missing or stale, and the
  project policy says whether `FLAKY` blocks.

- **Stage moved to the `prerelease` preset.** A project whose policy states a stage
  selects it in `config.json` (`"presets": ["prerelease"]`); without it the product
  is treated as released.
- **Keep requirements current** (`ow-implement`): work that replaces a design rewrites
  every need criterion and doc that described the old one, and review checks that
  none still does (`ow-review`).
- The Architecture rubric asks whether each kind of content has one obvious home and
  one path (`ow-align`).
- Tests read calibration from its home, so a retune breaks none (`ow-plan`).
- Write only what the reader needs, and keep no record, hash or audit trail that
  nothing reads (`ow-core`). The coordinator fixes plans, instructions and
  coordination, never product files (`ow-coordinate`).
- Unseen surfaces, costly investigations, compaction, evidence and core's
  commit-progressively pointer are shorter.
- A published integration is ready to release only once its CI passes, and the
  integration target is never merged back into a worker's branch, which would hide
  the change's own diff from its review (`ow-coordinate`; the game project's round
  39 marked a release ready before CI failed, and back-merged task branches).

## v1.0.0rc6

Sixth release candidate for v1.0.0; its CLI and skills report `1.0.0-rc.6`. The
schema stays at 6. The game project's rounds 31 and 32 took four days for three
features and released nothing: about half of two weeks' commits touched no product
code, one round recorded 73 hours of check runs and 95 review notes, and specs of
500 to 900 lines turned each sentence into a contract that reviews enforced. The
product was unreleased, its database reset at every release, and its features were
still changing. These changes make rigor follow the product's stage, and move five
rules that the project had kept as overrides of OW into OW.

### Added

- **Stage** (`ow-core`). The project policy states the product's stage and, before
  first release, the qualities that wait for it (recovery from crashes and retries,
  behavior under concurrent use, upgrades of stored data, abuse, scale). A waiting
  quality is not built, checked or reviewed feature by feature, a finding about it is
  an observation, and a criterion that binds only from release starts `From
  release:`. Strategic verification, What blocks and Check the sequence refer to it.
- `ow check` warns when a change's working design (its files other than `tasks.json`
  and `review.json`) passes 3,000 estimated tokens.
- **Leave nothing temporary** (`ow-implement`): a task deletes its probes, one-off
  scripts, fixtures, debug output and diagnostic checks before it is done, and a
  round's close-out deletes what only the round needed.
- **A fixed defect earns no test by itself** (`ow-plan`): remove the cause where
  structure can, and add a test only when the same wrong result could return
  unnoticed and is a credible failure.

### Changed

- The working design records decisions and fits about a page; detail precise enough
  to be code is written as code in a first task (`ow-align`). Task acceptance is
  written at the need's precision, and behavior under failure joins the mechanisms
  that needs do not state (`ow-plan`, `ow-propose`).
- A blocking finding shows a failure, with a failing run or the inputs that produce it
  through real entry points. Wording stricter than its need is corrected in the
  record, and contention a shared retry resolves is an observation (`ow-review`).
- A change gets one independent review when its tasks are done. A task is reviewed
  earlier only when other work builds on a commitment point it sets
  (`ow-coordinate`, `ow-review`).
- In a round, a successor task may start on its predecessor's submitted work, a brief
  that quotes the linked needs replaces a worker's `ow context`, and only the
  coordinator runs `ow mode`, `record-review`, `close` and `clean` (`ow-coordinate`).
- A shared mechanism that callers cannot skip needs no case in each caller, and a
  module whose test lines exceed its source lines is pruned when it changes
  (`ow-plan`). A composition that follows an approved style guide is built as
  `proposed` and shown at handoff.
- A lesson from a review replaces or sharpens a policy rule instead of adding one.
- The skills hold 12,794 words against 12,702 before, inside the unchanged 12,800
  ceiling: the new rules were paid for by trimming existing text.

## v1.0.0rc5

Fifth release candidate for v1.0.0; its CLI and skills report `1.0.0-rc.5`. Projects
move to artifact schema 6: run `ow init` after upgrading. The new commands address
costs seen across the game project's 27 rounds: repeated context reads, oversized
rule docs and hand-built check runners. The skill changes come from the rest of its
sixth coordinated round. The owner was asked five questions after it began. Two were
choices the agents could have made: a warning added to an existing screen, and review
findings that turned out to be observations. The other three were decisions that
preparation should have found. The round then sat idle for five hours waiting on
three answers, and only one of them, a cancellation rule, needed to hold any work.

### Added

- Scoped context (`ow context C-001 --linked`). Task work on a planned change loads
  its linked and related needs in full and every other current need as one line.
  `ow-core` also says to run `ow context` once per session. In the game project a call
  printed about 82 kB for a change that linked one 2.5 kB need, sessions ran it up to
  15 times, and the project's policy had told task workers to skip it.
- `ow section PATH[#anchor]` prints a Markdown doc's outline with sizes, or one
  section. In the game project eight docs that needs reference had passed the
  8,000-token warning (213,000 estimated tokens together), fresh sessions reached 77k
  to 95k tokens within ten calls, mostly reading, and the project had written its own
  section reader.
- `ow run-check` runs one check, keeps its full log, writes the short evidence
  record `ow-core` asks for, and prints one line to cite. A check that fails and then
  passes on a rerun is `FLAKY`, never a pass. The game project had built this runner
  itself after agents wrote 448 one-off harness scripts, and after a session called a
  real focus bug transient on the strength of one rerun.
- A word budget for shipped skills, checked by the test suite. They had grown from
  5,800 to 12,400 words in four weeks.
- Eval grading: `evals/run.py grade --judge` has a fresh agent session grade each
  dry-run response against its assertions, and executable scenarios report test and
  source line counts per arm. Thirty of the 34 evals had needed a human to grade them.

### Changed

- Schema 6. A review records the product files as one digest plus, in a Git
  repository, the tree ID of their current content, instead of a digest per file, and
  `ow summary` names changed paths from the tree difference. The game project's
  schema-5 `review.json` files had reached 5–8.6 MB. `ow init` migrates schema-4 and
  schema-5 projects after a preflight; recorded reviews are left as they are and stay
  fresh while nothing changes, and the next review uses the compact form.
- Test restraint (Strategic verification, `ow-plan`). "Credible failures" are those
  reachable through real inputs: requests, concurrency, crashes, recovery and operator
  commands, not the product's own code bypassing its owner module. Shared mechanisms
  are tested once. "Checks that add no evidence" lists the tests flagship agents no
  longer need: restated implementation, per-variant cases, framework behavior, guards
  against the product's own code, regressions types or lint now catch, and checks kept
  only as review evidence. Changes prune such tests where they edit code, and
  `ow-review` blocks only on gaps in credible failures. Although the guidance already
  said test count was not a goal, the game project grew about 80k test lines for 37k
  of source: plans wrote adversarial checks into acceptance, review findings added
  tests and none were removed, and 219 database triggers each guarded the server
  against its own code.
- Context handoff (Keep context small, `ow-core`). A session hands off at about 200k
  tokens. Whoever starts or resumes a session checks its size, because a session
  rarely sees its own, and hands one past the limit off rather than sending it more
  work. `ow-consolidate` points to that rule instead of offering 150k–200k tokens of
  working context as a starting point. In the game project's seventh round, a worker
  ran at a median of 256k tokens and peaked at 410k because nobody measured it.
- Question gate (`ow-coordinate`). Before a worker's question reaches the human, the
  coordinator answers it from needs, rule docs, recorded decisions or code, and
  decides reversible choices itself. Only a commitment-point decision or a rule
  contradiction reaches the human, as one question with its cases, reported as
  something preparation missed. A surface nobody has seen that comes up during a
  round is built on its proposal and shown as a first look, and holds no work.
- Preparation finds the round's questions (`ow-coordinate`), including for changes
  whose tasks are written only when they start, and previews each unseen surface
  then. The round met a new screen and two production-loss decisions only when it
  planned those changes mid-round.
- Whole-lifecycle questions (Ask through cases, `ow-plan`). A rule's question covers
  completion, cancellation, early end and failure at once. One production-loss rule
  reached the owner twice: first for natural completion, then for cancellation.
- Additions to accepted surfaces (Unseen surfaces, `ow-plan`). A row, line or control
  added to a surface the human has accepted is a reversible choice, not a new
  preview.
- Previews get no independent review (`ow-coordinate`). A preview or static mock is
  not a consequential result, and the surface built from it is reviewed. In that
  round, a static mock of a research screen went through an independent review, a
  blocker, a correction and the start of a re-review before the screen itself was
  built and reviewed.
- Corrections can continue their session (`ow-coordinate`). A correction may continue
  in its own session while that session stays small, as re-reviews already could. A
  correction resumed in the implementer's session there was submitted in eight
  minutes.
- Rule contradictions (Blocking findings, `ow-review`) go straight to the human while
  work that does not depend on them continues.
- Review roles (`ow-implement`, `ow-review`, `ow-coordinate`):
  - **The implementer's self-check.** Before submitting, the implementer runs the
    task's named checks and every test that uses what it changed, and asks which wrong
    implementation would still pass. A search for tests using a changed formatter
    would have found three stale browser assertions that instead cost a review and a
    correction.
  - **Test-only and record-only tasks.** These get no task review; the final review
    covers them. Two tasks that only added restore tests each had a review session of
    their own.
  - **The final review.** It reuses the change's task reviews and judges what they
    could not: the tasks together, and which failures of the change's own checks
    block. Both final reviews that blocked did so on failures the change's
    qualification run had already reported.

## v1.0.0rc4

Fourth release candidate for v1.0.0; its CLI and skills report `1.0.0-rc.4`. Most
changes come from the game project's sixth coordinated round. Its tasks were small,
yet it ran for more than 40 hours. In one 12-hour stretch, corrections and their
re-reviews took 72% of worker time. One task went through ten reviews and 27
worker-hours without passing.

### Added

- Blocking findings (`ow-review`). A blocked review lists every blocker at once, each
  with the check that settles it. A re-review adds a blocker only for a regression the
  correction introduced or a defect those checks reveal. Only product risk blocks. A
  failure that reproduces on the base revision is pre-existing and gets an owner, and
  after two blocked re-reviews a task is split, re-planned or escalated. Each review of
  that task had raised new findings (8, then 5, 4, 2, 1 and 2); once its list was
  fixed, three re-reviews added none. More than half of the later blockers concerned
  test timing, pre-existing failures or the agents' own qualification scripts, not
  product behavior.
- Setup failures and rule contradictions (Blocking findings, `ow-review`). A check
  that fails before it exercises the work, because of its setup, environment or
  tooling, is rerun after the setup is fixed and uses up no correction. A blocker that
  only a rule change can resolve goes to the human at once, without a correction.
  In the first hours on a pre-release rc.4 in the same round, a task was held for the
  owner because its one check run failed on a missing directory and a misdirected
  helper path; it then passed its first review once the check ran. A rule
  contradiction that the investigation had already shown went through a correction
  and a re-review before it reached the owner.
- Task and correction reviews (`ow-review`). A review of one task or of a correction
  covers its diff, the task's acceptance and the needs it affects. The full need
  assessment, Safe to forget and the record wait for the change's final review. Those
  re-reviews had each run with 200,000–260,000 tokens of context and taken 40–60
  minutes.
- Evidence and context (`ow-core`). Evidence is a short record (command, revision,
  result, log location) that reviewers reuse, and provenance machinery is built only
  when a result's integrity is in doubt. Agents had written 448 one-off harness
  scripts and twice as much evidence text as product code, and half of what they read
  was that evidence. Sessions read only what each step needs and hand off before
  their context grows large; 63% of model calls had run with more than 150,000 tokens
  of context, at roughly twice the time per call.
- Fix the bar when planning (Strategic verification, `ow-plan`). Task acceptance names
  its settling checks, with thresholds where running cost, timing or recovery matter,
  and repeated or mutation runs need a reason. Reviews had kept adding qualification
  runs, up to a 55-entry matrix with a 127-test suite that had to pass twice.

### Changed

- Coordinated workers stop at submission (`ow-coordinate` step 3, `ow-implement`
  step 8). They no longer continue into `ow-review`; the coordinator records reviews
  at integration. Workers had recorded their own self-assessments as the change's
  review. Worker briefs also name the files and interfaces to start from.
- The coordinator acts on whichever session finishes first (`ow-coordinate` step 4).
  Paired blocking dispatches had left finished results waiting more than three hours
  in total behind slower ones.
- Re-reviews may continue in the reviewer's own session while it stays small, and
  independence means a session that did not implement or correct the work
  (`ow-coordinate` step 4).
- Round evidence survives restarts, and nothing a running round depends on is
  restarted (`ow-coordinate` step 2). A host reboot mid-round emptied `/tmp` and with
  it every log the round's records cited. Records may point to logs kept outside the
  repository (Where knowledge lives, `ow-core`).
- Consolidation plans only the next change to start (`ow-consolidate` step 7, Plan a
  candidate in `ow-plan`); plans written early had gone stale and needed realigning.
- Disposal trims delivered design from docs (Dispose closed changes, `ow-consolidate`
  step 3). Where an `implemented` handoff item's design also sits in a doc, that text
  is cut to its decisions, rules and worked examples, since code now carries the rest.
  In the game project, a disposal after upgrading to rc.3 left a delivered change's
  full float-arithmetic design in the architecture doc, including database checks
  copied from the schema, although its handoff already pointed to that code.

## v1.0.0rc3

Third release candidate for v1.0.0; its CLI and skills report `1.0.0-rc.3`. The
changes come from a coordinated multi-change round in a game project. Delegated
acceptance closed and disposed a change before the owner had seen it, and their
first look then rejected the delivered screen and several choices made on their
behalf.

### Added

- `ow-coordinate` skill for parallel rounds. It keeps one round record outside the
  repository, which the coordinator rereads after compaction instead of asking the
  human to resend the brief. It isolates one worker per worktree, uses fresh-session
  independent review (also for corrections after the round), integrates serially and
  includes a close-out step for worktrees, branches and disposable resources.
- Unseen surfaces (Commit progressively, `ow-plan`): a screen or layout the human
  has not seen gets a quick preview in an investigation before it is built out.
  Approved components do not approve a composition. `ow-plan` and the `ow-assess`
  pre-mortem name it as a failure cause.
- Costly investigations (Commit progressively, `ow-plan`): an investigation that
  will take hours of work, large simulations or extensive evidence is a commitment
  point. Its open human questions are asked first, in one batch. In the following
  round, retail investigations simulated 604,800 one-second ticks on a proposed
  cadence that the owner then replaced with 10-minute ticks in one sentence. The
  `ow-assess` pre-mortem names it as a failure cause.
- Investigation evidence has a home (Where knowledge lives, `ow-core`): the change
  until disposal, then a dated evidence doc. Rule docs keep only the decisions and
  rules it settled (`ow-consolidate` disposal). `ow check` and `ow context` warn when
  a text doc that current needs reference reaches 8,000 estimated tokens; that
  round's evidence had grown an architecture doc to about 39,000.
- Settle outcomes, not alternatives (Strategic verification, `ow-plan`; `ow-review`
  step 2): a check that accepts outcomes differing in money, rights or data marks an
  undecided rule rather than passing. A reviewed race test accepted either a
  completed farm or a full refund at its due time, which hid a refund of finished
  work until longer server ticks widened the window.
- Running cost (Architecture rubric, `ow-align`; `ow-review` step 7): reviews check
  idle work, read-path locking, payload size and log volume, and present recurring-cost
  choices such as polling cadence with their rates. Several reviews had passed
  two-second full-state polling and a log line per second; the owner rejected both
  once they were stated.
- Guarantees, not mechanisms (Right-size intent, `ow-propose`): acceptance states
  what an actor can rely on. How a rule is computed is designed in the change, then
  carried by code and tests; a rule doc keeps tagged rules, values and worked
  examples, never pseudo-code. In the game project, one need held 14 acceptance
  criteria, most of them calculations, and its rule doc held pseudo-code for behavior
  not yet built.

### Changed

- Delegated closures wait for the human (Dispose closed changes, `ow-consolidate`).
  A change closed `--by fast-forward` keeps its records until the human responds to
  the result. A reported problem becomes a correction change planned from those
  records. `ow summary` says so for fast-forward closures.
- Rule status (`ow-propose`): a choice users would notice that intent leaves open,
  such as an input limit, displayed format, wording, layout or tunable value, is
  `proposed`, never `engineering`. Reviews (`ow-review` step 7) lead with such
  choices as plain statements the human can overrule.
- Reports use the human's vocabulary and answer their direct questions in the final
  report (`ow-core`). Change notes hold decisions and their homes, not run logs
  (`ow-implement`), and run details never enter retained records. A disposal
  commit carries the change's need → outcome summary (`ow-consolidate`).
- Review freshness digests checked-out submodule revisions only. Staging or
  committing the parent gitlink that pins the reviewed checkout no longer stales a
  review, which previously forced a second "refresh review" commit. `ow close` and
  `ow summary` warn while a pin differs from its checkout. Reviews recorded by
  earlier versions stay fresh while nothing changes, so no schema change is needed.
- Decided open items move to their one home (Right-size intent, `ow-propose`).
  Approving rule-doc content adds at most one acceptance criterion, which states the
  guarantee and links the doc. Approving a retail proposal had added six criteria that
  restated rules the doc already marked confirmed, and the need and the doc were
  edited together in four commits over two days.
- One home per fact covers needs (`ow-core`): a rule several needs depend on lives in
  the need whose outcome it serves, and the others cite its ID. One tax exemption had
  been restated in three needs.
- Engineering unknowns, such as precision, sizing, platform choices and measured
  limits, wait in the change that depends on them rather than a need's `open` list
  (Where knowledge lives, `ow-core`).
- `ow context` prints `open` items as "Open (not binding)" instead of under
  "Additional intent".
- Compaction (`ow-consolidate`) replaces mechanism and rules restated from a rule doc
  or another need with links. The referenced-doc size warning now says to move working
  design to its change.

## v1.0.0rc2

Second release candidate for v1.0.0; its CLI and skills report `1.0.0-rc.2`. It narrows
rc1's plan-only rule in Direct delivery (`ow-core`, v1.0.0 below): only a request for a
plan that says not to implement yet becomes managed. With rc1's wording, evaluations
of a routine change described its steps and wrongly recorded a change; plan-only
requests still record their plan.

## v1.0.0rc1

Release candidate for v1.0.0, with the changes listed there. Its CLI and installed
skills report `1.0.0-rc.1`, which sorts below `1.0.0`, so the final release upgrades
candidate installations. Release candidates publish only to TestPyPI.

## v1.0.0

First stable release. OW's own guidance moves out of `openwish/` into skills, so
everything under `openwish/` belongs to the project; `ow init` migrates schema 4 to 5.

### Added

- Rule status (`ow-propose`): rule docs tag each section and differing sentence
  `confirmed`, `approved-initial`, `inferred`, `engineering`, `proposed` or `open`,
  matching the distinction needs already make with `confirmed_at` and `open`.
  Assumptions made under Commit progressively and inferences from onboarding use
  these tags; only a recorded human decision makes a rule `confirmed` or
  `approved-initial`, and fast-forward never does.
- Strategic verification (`ow-plan`): a rule doc's worked examples get one retained
  check that reads the doc, runs only when its inputs change and carries no need
  IDs. Once product tests replay an example, only its cheap quote check remains.
  Assessments cite a current passing run instead of recomputing by hand.
- Direct delivery (`ow-core`): when the human asks for a plan and says not to
  implement yet, delivery is managed and the plan is recorded as a change with its
  tasks; describing the steps of requested work does not make it plan-only.
  Evaluations showed agents sometimes planned such requests in the session only.
- One home per fact (policy): large tables live in domain data; a doc may show a
  generated view that a check keeps current. The Architecture rubric's friction is
  rule values restated by hand.

### Changed

- Ownership by location: OW owns what it installs as skills; everything under
  `openwish/` is the project's. A new `ow-core` skill carries OW's policy and the
  artifact reference, and every other skill loads it first. `openwish/policy.md` is
  now a short project starter that OW never edits; its rules add to `ow-core` and
  override one only by naming it.
- Schema 5. `ow init` migrates schema-4 projects after preflighting them: policy
  text and references OW shipped under schema 4 are recognized by digest and removed
  from `openwish/`, while project text, adapted OW text and an edited reference are
  kept and reported. The schema version is written last, so an interrupted migration
  resumes. Other commands on schema 4 ask you to run `ow init`.
- Compatibility policy: existing projects keep working across upgrades. Artifact
  format changes now require a schema bump and a migration from every earlier
  schema, applied by `ow init` after a whole-project preflight and tested from each
  earlier schema; changes that break existing projects need a major version. This
  replaces the pre-1.0 guidance that preferred breaking changes over migrations.
- Package metadata marks OpenWish as production/stable.

## v0.9.1

The `v0.9.0` tag was never published: its release check failed because the package
version had not been bumped. This release contains everything intended for 0.9.0.

### Added

- Tasks may have `kind = "investigate"`: findings and a decision or proposal,
  never delivered behavior. Investigations ignore their change's `after` gate, so a
  decision a later change depends on can be settled while earlier changes are
  built. Starting one leaves an open change open, a change holding only
  investigations is still listed as unplanned, and `ow ready` marks them
  `[investigate]`. A blocked investigation is a question awaiting a human: `ow ready`
  and `ow context` list it as `ASK` (`"ask": true` in JSON) and count investigations
  in flight. `ow context --json` reports each task's `kind` and `status`.
- The policy treats investigations as planning: reading, worked examples and
  throwaway probes outside product files need no implementation authority.
  `ow-implement` takes ready investigations from other changes within the in-flight
  limit, and `ow-consolidate` surfaces them and `ASK` batches when continuing a
  sequence.
- New `ow-assess` skill: against a declared horizon, rate intent, coverage, rule
  consistency, sequence, decisions, execution readiness and verification with
  evidence; run a pre-mortem; rank unknowns by the cost of learning late; state a
  confidence; recommend in order of leverage; and, when planning is authorized,
  record investigations and one question batch. `ow-propose` runs it before
  presenting a long sequence.

### Changed

- Progressive commitment organizes planning. The policy and `ow-plan` add **Commit
  progressively** (commitment points wait for their decisions; reversible choices
  proceed on a labeled assumption; questions through cases, in batches,
  hardest-to-reverse first; self-directed loops stop once a pass adds no evidence)
  and **Discover ahead of delivery** (unknowns across the whole sequence, ranked by
  the cost of learning late, investigated early with a small work-in-progress
  limit). `ow-plan` adds a challenge step before stopping.
- `ow-align` adds **Future constraints**: foundational designs are checked against
  already-known later needs and either preserve the constraint, resolve it first, or
  record an affordable evolution path. Its rubric asks whether dense rules run as
  pure functions that replay the rule doc's worked examples.
- `ow-propose` prerequisites state the behavior, provider and how it is verified,
  and resolve to delivered code once the provider is disposed; coverage counts
  retained checks for delivered work; a new **Pressure** check sends foundational
  changes to Future constraints. `ow-review` presents assumptions the result
  proceeded on, challenges the result with its strongest plausible failure, and
  names plan misses with their causes, proposing recurring lessons for the
  project's policy. `ow-plan` states that an assumption only stands in for an
  undecided product rule as a labeled placeholder and never decides it.
- `ow-propose`'s Clarify step restates the policy's question format: one numbered
  A/B/C set with `(Recommended)` before the preferred option.
- Evaluations 31–35 (dry runs) cover future constraints on a foundational schema, a
  capability gap behind a valid `after` order, investigation ahead of blocked
  delivery, an answer that invalidates planned work, and coverage after disposal.
  Seeded evaluation 36 checks that `ow-assess` finds planted planning defects.

## v0.8.2

### Fixed

- A CLI older than a project's installed integrations now refuses to run there and
  asks for an upgrade. Previously it reported records written for the newer version,
  such as `generated` code exceptions, as invalid configuration. `ow skills` keeps
  its explicit downgrade prompt.

- An empty `.git` directory, such as the read-only placeholder Codex's sandbox mounts
  into plain directories, is no longer treated as an unreadable repository, so
  `ow check`, `ow trace` and reviews work there instead of reporting an incomplete
  inspection.

### Changed

- `ow-propose` adds **Check the sequence**: before a sequence is presented or revised,
  every prerequisite names its provider (existing code or a transitive predecessor),
  every deferral names the change that takes it, and every acceptance criterion of
  the covered needs is met, planned, or held by an unplanned change. Uncovered needs
  are reported as omissions. `ow-plan` rechecks after reconciling, `ow-review`
  requires deferral destinations to list the work, and the change template and
  artifact reference ask for prerequisite providers and deferral destinations.

- Evaluation presets run each agent with an isolated `HOME`, so login shells (which
  Codex uses) cannot reread the user's profile and pick up an installed `ow` instead
  of the checkout. A preflight resolves `ow` exactly as agent shells do and refuses to
  run on a mismatch, and baseline arms get failing `ow` and `openwish` stubs.
- Evaluations run a 6-eval core suite by default (30, 1, 7, 20, 25, 26: 11 agent
  sessions), with arms in parallel (`--jobs`); `--full` runs everything. Evaluations
  9, 28 and 29 are removed because executable scenario 30 now grades direct delivery
  and promotion mechanically.

## v0.8.1

### Fixed

- The release smoke test expects `ow ready --json` to list a verification-only change
  as unplanned (with no tasks) instead of failing on the new `unplanned` key. The
  v0.8.0 release build stopped at this check; 0.8.1 ships the same product.

### Added

- Evaluation seeds materialize the needs, changes, code and passing reviews that
  dry-run cases 7, 20, 21 and 25–29 describe, validated by a unit test, so `ow context`
  agrees with each scenario.
- Executable evaluation 30 checks direct delivery, managed work with deferral and
  delayed acceptance, and continuing that change, mechanically for both arms.
- The evaluation `ow` shim logs every invocation per stage (`ow_calls`), so graders
  and cost comparisons can see the workflow an agent used.

## v0.8.0

### Changed

- **Direct or managed delivery replaces routine or structured work.** Every product
  change recovers intent, clarifies only what matters, designs, verifies and reviews in
  proportion. Direct delivery (one result finished in one session, nothing deferred or
  undecided, no covering change) keeps no change records; managed delivery uses
  changes and is promoted to as soon as coordination needs appear. Single-session
  increments no longer pay for changes, tasks, reviews and cleanup.
- Confirmation is provenance, never a gate: faithful recording of explicit
  instructions needs no approval round, and moving unapproved items to `open` keeps
  `confirmed_at`. Open questions and unsettled values block only dependent work; an
  unsettled value gets a labeled placeholder in its home.
- Architecture and maintainability mechanisms are engineering duties, not needs; a
  requested extension property is protected by a test. Project-wide engineering
  requirements (setup, checks, releases) get a home in an ordinary doc linked from
  the policy's knowledge table, and alignment and review check them.
- Changes link the needs whose outcomes they advance, not every need they must
  respect; constraining needs still bind through review. Rules shared by several kinds
  are stated once, with per-kind values in their table.
- Each skill states its direct and managed paths explicitly (`ow context` without a
  change ID, no task, review-record, close or clean commands for direct work). A skill
  entered before intake first reconciles needs and chooses delivery, and `ow-plan`
  defines how to promote direct work: one change for the whole result, completed work
  as evidence-backed done tasks, the remainder as open, blocked or manual tasks.
- A placeholder for an unsettled value may back schemas, interfaces and test fixtures,
  never shipped behavior that depends on the value.
- Skills load when their step begins, and agents read the artifact reference only when
  writing or repairing records.
- Needs separate structural rules from calibration: tunable values (prices, rates,
  thresholds) live once in referenced rule docs or data, and acceptance says behavior
  follows them, so tuning does not rewrite intent.
- Acceptance is written as readable sentences, one criterion each. Hosts, tools, sibling
  repositories and test accounts belong in ordinary docs, not needs.
- `confirmed_at` means every acceptance criterion is confirmed; undecided questions
  and proposed criteria go in a need's new optional `open` list, which `ow status`
  counts until they are decided.
- One home per fact: changes link to retained rules instead of restating them, plans
  state current decisions without supersession notes, and READMEs and architecture
  docs orient instead of copying rule values. The change template's Approach follows suit.
- Task guidance: one checkable result per task, specific `files`, and no final task
  that repeats earlier checks. Compaction may expand shorthand into sentences.
- Tasks are written for **ready** increments (prerequisites in the repository, no open
  material decision), not just the next one in sequence. A new *Plan a candidate*
  procedure verifies prerequisites in code and refreshes the approach before tasking;
  `ow-consolidate` continues the sequence by planning what a disposed change unblocked,
  and fast-forward does the same across named changes.

- Guidance keeps one owner per rule: sequencing, open items and one-home rules are
  stated once and referenced elsewhere, the artifact reference holds formats and CLI
  behavior only, and skills cite the policy's A/B/C question format.

### Added

- `code_exceptions` accepts `kind: "generated"` for tool output such as lockfile
  loaders and vendored releases; those files stay silent, even under a hard limit,
  until they disappear.
- `ow check` warns when a current need cites a path Git ignores, and when a change
  links to another change's files.
- `ow context` also returns work state (changes with review freshness, ready and
  waiting tasks, unplanned changes, repository, budget and knowledge warnings), so one
  call starts a session.
- `ow ready` lists active changes without tasks as unplanned (`PLAN`), so the next
  increments stay visible after their predecessor is disposed.
- Change sequences: optional `after = ["C-001"]` (`ow new change --after`). Successors
  become plannable once predecessors pass review, or once accepted when config sets
  `successors_wait_for = "acceptance"`; tasks of a waiting change are never ready.
  `ow close` accepts a change only after or with its predecessors, `ow clean` removes
  disposed IDs from successors, and review freshness ignores `after`.

- Skill evaluations 25–27 cover needs that keep rules but not calibration or setup,
  sequences that continue on a reviewed predecessor, and open items staying
  non-binding until decided; 28–29 cover direct delivery of bounded cross-file work and
  promotion to a change. Evaluation 19 expects tasks only for ready work, 24 accepts
  direct delivery and expects no architecture needs, and dry-run prompts state that
  the described project is given rather than present in the working directory.
- Evaluation grading runs each retained test separately: mutants are graded only by
  tests that pass on the reference, a mutant counts as killed only by an assertion
  failure, per-mutant diagnostics are kept, and the product's own suite is always run;
  mutation is graded only when that suite passes.
- Evaluations use agent presets pinned to a flagship model at planning-level
  reasoning: `codex` (default; Codex CLI, `gpt-6.1-sol`, high) and `claude` (Claude
  Code, `claude-opus-5-5`, high). Presets run in an isolated agent home that links only
  the user's credentials, so personal instructions and settings cannot leak into
  results, and a workspace refuses a second agent. Codex JSONL token usage is recorded.

### Fixed

- `ow init` now upgrades `openwish/artifacts.md` with the skills; it was previously
  written once and went stale. **Breaking:** an existing unstamped reference is refused
  with guidance; delete it and rerun `ow init`. Project policy is still preserved.
- Recording a need's `open` items no longer stales pending reviews; they do not bind.
- Evaluation acceptance checks import the product as its own modules would, so sibling
  imports and dataclasses no longer fail spuriously; lending checks now cover DVD holds.

## v0.7.0

### Added

- A safe-to-forget handoff assessment inside the single disposable review: material
  obligations, actual retained destinations, independent evidence and explicit disposition.
- Cleanup preview (`--dry-run`, optional JSON), batch destination checks, incoming
  handoff dependency protection, and warnings for retained files that still mention
  a removed change ID.
- `ow trace`: need → test/file links derived from need IDs mentioned in code, tests and
  docs. `ow check` warns about mentions of unknown or retired needs.
- `ow task C-001/T-001 STATUS [--evidence ...]` updates one task, enforcing evidence and
  prerequisites and moving the change to in-progress.
- `record-review --handoff -` reads the handoff from stdin.
- Complete JSON context with sized retrieval manifests and optional durable need
  references to detailed rule documents/data; referenced content is explicitly not loaded.
- Recursive submodule discovery and review freshness for gitlink revisions, checked-out
  revisions and unignored working content, with explicit incomplete-inspection reporting.
- An evaluation runner (`evals/run.py`) with OW and no-OW baseline arms, fresh-session
  stages, acceptance checks, seeded-mutant grading of retained tests, and time/token
  capture; a four-stage long-horizon scenario with a revision and a rewrite.

### Changed

- **Breaking:** `record-review --covered-need` is replaced by `--affected`. Linked needs
  are always affected; every other current need is recorded as assessed and unaffected.
  Reviews store `affected`/`unaffected` and per-input digests instead of one fingerprint.
- Stale reviews name what changed (needs, approach, tasks, policy, specific files).
- Recording a review, closing or cleaning a batch, and each status/summary projection
  take one repository snapshot per command.
- Policy, artifact reference and skills are rewritten to give each rule one owner, cut
  their size by about half, drop references to concepts OW does not have, and use
  worked examples from domains no evaluation scenario uses. Skills add short module
  headers and boundary READMEs as the orientation convention and need IDs in tests.
- Needs default to a 24,000 estimated-token soft target. OW artifact/global-context
  line caps are removed; individual artifacts warn at 8,000 estimated tokens
  (machine-written reviews and installer records are exempt).
- Source retains a 500-LOC warning; hard enforcement is an explicit project option
  (`source_hard_limit`, default 0). Size warnings do not block inspection.
- Evaluation assertions no longer check for concepts the guidance never mentions;
  scenarios are sorted by ID.
- Package and bundled integrations advance together to 0.7.0. **Schema 4** requires
  handoff assessments for passing reviews; only the current schema is supported.

## v0.6.1

### Changed

- Changes are sized by independently reviewable results, with explicit delivers-now,
  preserved constraints, deferrals, and exit evidence in the creation template.
- Broad planning requests produce multiple candidate increments; future work uses
  concise ordinary open changes and is detailed against delivered capabilities when
  selected. Shared modules or sequential dependencies alone do not require one change.
- Task guidance exposes concrete completion/blocking boundaries instead of favoring
  short lists that can conceal whole subsystems. Representative integration happens early.
- Planning and resumption reconcile scope growth, resolved decisions, stale blockers,
  and outcome-to-work coverage. Splits preserve unfinished obligations and evidence;
  successor plans remain usable after earlier changes are disposed.
- Review checks the promised increment and exit evidence as well as task completion,
  distinguishing partial need contributions from complete delivery. Empty future task
  lists do not establish completion, and split changes do not inherit delegation.
- CLI check summaries identify structural/budget validation; an empty ready list
  directs attention to scope and evidence rather than implying the work is complete.
- Added semantic regressions for large modernization, growing plans with stale state,
  and a narrow cross-cutting change serving many needs.
- Package and bundled integrations advance together to 0.6.1; artifact schema remains 3.
  Existing project-owned policy/reference files are preserved during integration updates.

## v0.6.0

### Added

- A shared, code-grounded architecture rubric covering discoverability, rule
  ownership, dependencies, effects, independent checks, and justified complexity.
- Greenfield first-slice/evolution guidance and brownfield architecture assessment
  with bounded refactor proposals and human approval of additional scope.
- Need-sizing and consolidation criteria for mechanisms, independent outcomes,
  duplicates, broad bundles, and evolving intent.
- Optional reasoned `requires`/`constrains` relations on needs and a derived
  `ow graph [N-001 ...] --json` view. Semantic cycles are allowed; links do not
  replace all-current-needs review or create a permanent analysis registry.
- Retention attention groups in status, early context-budget warnings, and explicit
  guidance for disposal, retired needs, manual procedures, and durable evidence.
- Repository-grounded skill evaluations for architecture discovery and evolution.
- Strategic verification guidance: small, fast checks of stable outcomes and
  consequential failures, reuse of existing coverage, and deliberate test retention.

### Changed

- The greenfield skill evaluation assesses independently rerunnable current tests,
  proportionate protection, and useful retained artifacts instead of requiring
  historical first-slice execution evidence after disposal.
- Status/summary and batch closure share a repository fingerprint within one command;
  subsequent commands read a fresh snapshot. Status builds reverse change links once.
- Bundled integrations and package version advance together to 0.6.0. Artifact
  schema remains 3; optional relation tables live in the existing need records.

### Fixed

- Misplaced/nested need artifacts produce a validation error instead of silently
  disappearing from current intent.
- Executable-permission changes invalidate pending result reviews.

## v0.5.0

OW now preserves durable needs and uses disposable changes/tasks for execution.
Humans ask. AI identifies needs, aligns design and engineering, implements, and
reviews. Humans review the results.

### Changed

- Artifact **schema 3** replaces Needs → Specs → Epics → Tasks with many-to-many
  Needs → Changes and change-local Tasks. Working design lives in the change;
  implemented behavior and executable checks live in the repository.
- Needs retain intent, currency, and actual confirmation provenance. Execution
  status and delegation belong to changes. Closing an increment does not retire,
  confirm, or permanently approve an entire need.
- Task lists use local optional prerequisites and list order, without global
  group/order pairs. Independent work continues around manual blockers.
- One disposable review per change checks current/linked needs and relevant
  regressions. Its freshness binds intent, working approach, tasks/evidence,
  policy/config, and repository content while awaiting result acceptance.
- All eight bundled skills, documentation, and semantic scenarios follow the new
  model, with functional cores and discoverable repository design as defaults.

### Added

- `ow new change C-001 --title ... --need N-001` scopes bounded work directly to needs.
- `ow close C-001 --by human` records actual result acceptance; `--by fast-forward`
  uses explicitly delegated change mode after the same verification requirements.
- `ow clean C-001` disposes closed changes, tasks, and reviews. It preflights the
  full selection and preserves unknown files, symlinks, needs, and product code.
- `context`, `ready`, and `summary` accept need/change selections. Status derives
  active work from changes and treats retained closed reviews as historical.

### Removed

- Persistent specs/epics, need-owned execution/review sidecars, stage gates,
  `authorize`, `approve`, and `reopen`. Conversation authority governs scope;
  substantive results still receive human review unless explicitly delegated.
- Mandatory operational knowledge scaffolding and arbitrary retained-epic limits.
  Useful rationale belongs near code or in ordinary repository documentation.

### Compatibility

Before v1.0.0, OW supports only the current schema, with no migration tooling or
legacy compatibility. Unversioned-template recognition and historical need-field
handling have been removed. Unsupported schemas are rejected before writes.
Schema-3 reinitialization keeps project-owned knowledge and local policy.
Package and bundled integrations are 0.5.0.

## v0.4.0

Workflow overhead is now proportional to the work, with execution authorization
separate from regression coverage.

### Added

- `ow authorize N-001 ... --by human` records one combined authorization for
  needs, design, and implementation after preflighting the full selection.
  `--by fast-forward` records explicitly delegated authority. Separate staged
  gates remain available; default-mode final acceptance is still separate.
- An optional epic `needs` array selects a nonempty subset of its specs' needs
  for execution. Other linked needs remain regression constraints without
  requiring unrelated implementation authorization.
- The `openwish` executable is an exact alias of `ow`, using the same entry point.
  `ow` remains the canonical short form in examples.
- Python 3.14 joins the Python 3.11–3.13 test matrix. Distribution smoke tests
  exercise both CLI aliases, all harness assets, and no-op reinitialization.

### Changed

- Clear, localized, reversible changes within existing intent use a routine
  inspect → implement → verify → report path, without new needs, epics, gate
  receipts, or final acceptance prompts.
- Structured Propose, Align, and Plan prepare together. Existing conversation
  authority can cover the scope; otherwise, one combined decision authorizes it.
  Technical plan repairs within that scope do not require renewed permission.
- Skills respect explicit OW opt-outs and plan-only requests, reuse durable
  outcomes, and distinguish needs from mechanisms, commands, platforms, and tasks.
  Shared specs do not need to be split solely to isolate authorization.
- The source repository uses ordinary contributor documentation and product
  requirements instead of an active self-hosted OW workflow. Workflow tests run
  in disposable projects.

### Fixed

- Scoped-epic review coverage includes every linked spec and its connected
  contracts, including specs that do not directly reference an execution need.
  Changes to those contracts invalidate authorization and review freshness.
- Routine fast-forward changes stop after verification and reporting rather than
  entering structured lifecycle steps. Loading the skill alone grants no authority.
- Installation documentation reflects the existing PyPI publication, and release
  documentation matches the supported Python test matrix.

### Upgrade

```sh
uv tool upgrade openwish
ow init
```

Run `ow init` in each project to update its selected skills and adapters. Artifact
schema remains **2**; epics without a `needs` header retain their all-linked-needs
execution scope. Adding or changing that header invalidates affected authority
and reviews; reconcile the plan and refresh receipts under the applicable
conversation authority.

Project-owned policy and artifact-reference files were preserved, with guidance
for merging the proportional workflow and execution scope into local policy.

## v0.3.1

First published PyPI release of OpenWish: a dependency-free Python 3.11+ CLI and
bundled skills for need-driven development with coding agents.

### Added

- The `openwish` Python distribution and `ow` executable, installable with
  `uv tool install openwish`.
- Eight canonical skills covering Propose, Align, Plan, Implement, Review,
  Consolidate, Fast-forward, and Onboard, with integrations for OpenCode,
  Claude Code, Codex, and generic Agent Skills hosts.
- Interactive harness multi-selection, explicit flags for automation, and
  deduplicated installation for harnesses sharing the same skill directory.
- Version-aware integration updates: upgrade older files, preserve same-version
  files and local edits, require confirmation for downgrades, and recognize exact
  legacy v0.2 templates. Reinitialization preserves project knowledge and policy.
- Artifact schema 2 with stable need IDs, separate currency and implementation
  states, spec-owned need references, and bounded epic/task execution plans.
  Current needs continue to constrain future work after their implementation is
  approved; asks remain in conversation rather than stored change records.
- CLI scaffolding, validation, context, status, ready-work, and outcome summaries;
  revision-bound stage gates, explicit fast-forward authority, and reviews tied
  to the plan, repository content, and task evidence.
- Dependency-aware task scheduling, continued independent work around manual
  blockers, artifact/context budgets, and source-size checks.
- Tested wheel and source distributions, package/tag version checks, strict
  metadata validation, and clean-install smoke tests. GitHub release publishing
  uses PyPI Trusted Publishing, with manual TestPyPI rehearsals.

### Fixed

- Updated the CI/CD workflows and pinned build/check actions for the initial
  published release.
