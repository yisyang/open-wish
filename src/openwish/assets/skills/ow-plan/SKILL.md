---
name: ow-plan
description: Turn an aligned OW change into executable tasks and proportionate verification, or plan direct work in the session. Reconcile grown scope or stale plans before execution. Respect plan-only requests and OW opt-outs.
---

# Plan

Load `ow-core`, then read `openwish/policy.md` and the affected source and tests.

- **Direct:** run `ow context`. Plan in the session: the requested result is the
  boundary; name the files, the checks (Strategic verification below) and what
  stays unverified. Write no tasks.
- **Managed:** run `ow context C-001`, read the change's approach, and follow the
  steps below.

1. **Confirm the boundary** (Right-size delivery in `ow-propose`): delivers now,
   preserves, defers, exit evidence. If the plan already exists, apply Reconcile the
   plan below before trusting it; for a change without tasks, apply Plan a candidate.
2. **Write tasks** in `changes/C-001/tasks.json` (format in the `ow-core` artifact reference)
   using Task sizing below. Add `depends_on` only for real prerequisites within the
   change; order the list sensibly. Mark observations only a human can make as
   `kind: "manual"`.
3. **Plan verification** using Strategic verification below.
4. **Check coverage.** Every delivers-now result and consequential constraint has
   planned work or existing direct evidence; every task serves the scope. Run
   `ow check`; passing structure does not make a plan feasible.
5. **Challenge the plan.** Name the strongest plausible reason it would fail: a
   capability nobody provides, a later need it would force rework for, an unchecked
   assumption, an environment nobody has accessed, a surface the human has not
   seen. Open the files the plan rests on: trace each value from where it is written to
   where it is read, and every caller, trigger and link of what changes; check that
   each figure a screen promises exists in every case it is shown for. Repair the plan,
   or add an investigation (Discover ahead of delivery below). A plan whose commitment
   other work builds on, or that cannot be cheaply undone, also gets a fresh reader
   (`ow-review`) where a second session is available.
6. **Stop or continue.** Plan-only requests present the increments, approach, tasks
   and open questions, then stop. Otherwise, if authority or a consequential choice
   is missing, ask once (Commit progressively below). A question holds only the
   tasks whose result depends on it, and authorized work needs no fresh approval:
   continue to `ow-implement`.

## Task sizing

A task is a concrete unit of implementation or investigation whose result can be
checked directly. Its acceptance states one checkable behavior or piece of evidence
in a sentence or two, not "build the subsystem and test it"; five criteria are
usually several tasks. Write it at the need's precision, as an outcome its owner
could observe: a mechanism named there (a function, an order across unrelated
actors, an exact instant) becomes a contract that every review enforces. `files`
names specific paths, or stays empty.

**No invented policy.** Could an implementer finish the task without inventing a
material product rule? Record the needed behavior, actors, exceptions, units,
boundaries and consequences (money, permission, recovery) in their retained home
(need, rule doc or domain data) and link it from the approach, which keeps only
this slice's design and fixtures. "Late fees start after 14 days" does not say
whether day 14 is late, whether closed days count, or which timezone applies: work
a boundary example and get a decision first. An investigation task
(`kind: "investigate"`) ends with findings and a decision or proposal, never with the
feature claimed as delivered; delivery tasks that need its answer depend on it.

- Split when completion needs unrelated evidence, hidden design, or separately
  blockable work. Promote an independently acceptable deliverable to its own change.
- Keep coherent implementation and its focused checks in one task. No task per file
  or function. A short list that hides projects is worse than a longer honest one.
- Integrate representative behavior early; no final "integrate and test everything"
  task that first proves the parts work together or repeats earlier checks.
  Whole-increment criteria belong in the change's exit evidence.
- Decide early where each material rule and check will be retained. Approved
  deferred detail goes into its own open change or domain data now.

## Commit progressively

- **Commitment points** are where a wrong answer becomes expensive: persisted data
  shapes and migrations of user data, rules that move money or grant permission,
  public or cross-component interfaces, deploys and other outward effects, and
  removing behavior people rely on. Work toward a commitment may proceed; the
  commitment itself waits for the decisions its result depends on. Block the
  smallest coherent unit: a task, not its change; a change, not the sequence.
- **Reversible choices** can be changed later within code and tests alone, with no
  stored data, published contract or outward effect to migrate. Ask with a
  recommended option. If work reaches the choice unanswered, proceed on the
  recommendation: label it `proposed` in its home (Rule status in `ow-propose`),
  keep the question in `open`, and name it in the next report. An assumption is
  only a labeled placeholder: it never decides the rule or reaches a commitment
  point.
- **Unseen surfaces.** A screen people will work in that the human has not seen is
  costly to learn late. Before building it out, show a quick preview (sketch, static
  mock or screenshot) in an `investigate` task that awaits their reaction, and
  record the accepted composition. A control added to an accepted surface, or a
  composition that follows the policy's approved style guide, is a reversible
  choice shown at handoff.
- **Costly investigations.** An investigation needing hours of work or large
  simulations is a commitment point: first ask the questions that would change
  what it measures.
- **Ask through cases.** Show an ordinary case, a boundary, competing claims, and a
  failure or recovery, each with the outcome every option produces. Cover the rule
  across its whole lifecycle (completion, cancellation, early end, failure) in one
  question, so the decision does not come back as a second question. Humans choose
  product consequences; settle technical facts (library behavior, performance,
  access) with a bounded experiment instead of a question.
- **Batch questions.** One numbered A/B/C set per pause, hard-to-reverse first, each
  naming the work it holds. An unanswered question is an investigation marked
  `blocked` with the question as its evidence; `ow ready` lists them as `ASK`. Fold each answer into its home (need, rule doc or data),
  then apply Reconcile the plan.
- **Bounded loops.** Repeat inspect, investigate, ask only while each pass adds
  evidence, tests an alternative or resolves a contradiction. When a pass does none
  of these, stop and present what remains.

## Discover ahead of delivery

For a sequence, look for consequential unknowns across every open change. Rank them
by the cost of learning late: how much later work depends on the answer, whether it
shapes persisted data or a public interface, how long finding out takes, and the
last point it can arrive without disrupting work.

Give each one an `investigate` task in the change whose result depends on it.
Investigations run before that change's predecessors pass, and starting one does
not start the change. Keep two or three in flight (in progress or `ASK`), so a
human gets one question batch at a time. Place findings in their retained home; a candidate holding
only investigations is still unplanned.

## Plan a candidate

A candidate is an open change without delivery tasks (investigations may have run);
`ow ready` shows it as `PLAN` once its `after` predecessors pass. Plan it when it is
about to start: a plan written earlier goes stale while other work lands.

1. **Verify its prerequisites in the repository** (code, interfaces, checks); a
   passing predecessor is a reason to look, not proof. If one is missing, record
   that in the change and stop; add any missed predecessor to `after`. If a material
   decision is open, task only work whose result does not depend on it, plus
   investigations that can run now. Rewrite prerequisites that cite a disposed
   change as the delivered code and checks.
2. **Refresh the approach** to what was actually delivered: real interfaces, names
   and constraints replace old assumptions. Material design differences return to
   `ow-align`, intent changes to `ow-propose`.
3. **Write tasks** as above, then continue only within authorized scope.

## Promote direct work

When direct work needs coordination (`ow-core`), create one change for the whole
requested result, not only the remainder:

1. Write scope, approach and exit evidence from the repository as it now is, not
   as session history.
2. Record completed work as done tasks only with direct evidence, carrying its
   checks forward; do not redo verified work.
3. Add the remaining work as open, blocked or manual tasks, and new questions to
   the need's `open` list.
4. Continue independent work under the same authority.

## Reconcile the plan

On resumption, new requirements or changed decisions, compare the conversation,
needs, scope, tasks, evidence and the actual repository:

1. Resolve contradictions first. If a decision is recorded but its task still waits
   on it, update the task and its dependents. Mark a task done only with evidence
   that its whole acceptance is met; keep remaining application or observation
   work visible.
2. Recheck scope with Right-size delivery. When splitting, give each unfinished
   obligation to a specific change or task, repair qualified IDs and dependencies,
   and keep useful evidence with the work it supports. Moved work is not done work,
   manual checks stay, and pending reviews must be refreshed. After splitting,
   reordering or deferring, recheck the affected sequence (Check the sequence in
   `ow-propose`).
3. Recompute `ow ready`, continue independent authorized work, and ask only for
   missing evidence, authority, or material scope decisions.

## Strategic verification

Scale checks to the change's complexity, impact and risk: choose the smallest set of
fast, independent checks that protects the affected needs. A low-impact change, such
as a wording fix, gets no permanent test. Test count and coverage percentage are not
goals.

- **Run what the change touches.** Batch related edits, then run the tests of the
  files they touched, with the runner's related-tests mode where it has one, which
  also selects the tests of code that imports them. Run a whole module or suite only
  when shared code, test setup, configuration, dependencies or a public contract
  changes, and once before release. Rerun only failed cases, after a change that
  could alter them. Stop when the acceptance and required gates pass.
- Ask what could break, which checks already protect it, and what stays
  unverified.
- **Lowest real level.** Check at levels that add distinct evidence. Reading or
  arithmetic settles what it can; else test at the lowest level where the result is
  real: a saved value is not real against an imitated database, and a calculation needs
  no browser. The acceptance names the level, or says no test is needed.
- **Ready states.** Start a test from a state the product's own code builds; rows
  written by hand break rules the product keeps. When setups keep failing, repair the
  shared start, not each test.
- Derive expected results from intent, not from the implementation. A harmless
  refactor or a retuned value should leave tests passing; violating a need should
  fail one. Tests read calibration from its home rather than restating values.
- **Settle outcomes, not alternatives.** A check that accepts several outcomes for
  one input, such as a race that may end either way, is evidence only when intent
  allows each of them. When they differ in money, rights or data, the rule is
  undecided: ask, or record it in `open`, rather than pass the check.
- Avoid asserting incidental wording, layout, helper names or private call order.
  Assert exact text, schema or layout narrowly when it is a real contract.
- **Credible failures.** Cover credible costly failures (data loss, wrong charges,
  privacy leaks) even unrequested: those reachable through real inputs such as
  requests, concurrency, retries, crashes and operator commands, narrowed before
  release by the `prerelease` preset. The product's own code writing outside its
  owner module is never credible. A threat model in the project policy decides when
  there is one. A coverage target is not correctness.
- **Test shared mechanisms once,** where they are implemented (locking, idempotent
  retry, recovery, authorization). Make one hard to skip: a wrapper every caller goes
  through, with types or one static check failing a bypass. Its users then need no
  case of their own; otherwise each gets one case showing it is wired in, not its
  own matrix.
- **Checks that add no evidence.** A check earns its run time only by catching what
  types, lint and review cannot. Do not write tests that restate the implementation,
  its constants or generated output; exhaustive input permutations where one case
  per materially distinct scenario suffices; tests of framework, library or
  generated-code behavior; guards against the product's own code bypassing its owner
  module; or checks kept only as review evidence.
- **A fixed defect earns no test by itself.** "So it cannot happen again" is not a
  reason: most such tests guard a slip nobody will repeat, and every later run pays
  for them. Remove the cause where structure can (a type, a constraint, one shared
  helper). Add a test only when the same wrong result could return unnoticed and is
  a credible failure, preferably as a case in an existing test.
- **Link checks to needs:** a retained test protecting a need-level outcome mentions
  the need ID in its name, docstring or comment for `ow trace`; source and helpers
  stay untagged.
- **Recompute worked examples once.** A rule doc's worked examples get one retained
  check that reads their inputs and expected results from the doc; a value it must
  restate quotes the doc text, so editing either side fails it. Keep it small,
  outside shipped code and without need IDs; adding it is implementation, not
  investigation. Once product tests replay an example (Architecture rubric in
  `ow-align`), keep only the quote check. Reviews cite its passing run instead of
  recomputing by hand.
- **Fix the bar when planning.** Each task's acceptance names the checks that settle
  it, with commands. Efficiency is stated as the least total work for the same result. A
  number is a bar only when a need or the human sets it, or when exceeding it does harm;
  name the harm. Reviews judge against them (Blocking findings in `ow-review`).
  Acceptance never asks for repeated runs or case grids.
- Keep routine verification under five minutes and name any slower checks needed.
  A change that edits code deletes or merges the tests there that protect no
  credible failure.
- Iterate on layout against a fixture page that renders the real components over
  in-memory data, and run the slower end-to-end check last. Split a check whose
  single run exceeds the routine budget so its parts run in parallel, and begin at
  a ready state (above) where the test does not exist to prove the path to it.
