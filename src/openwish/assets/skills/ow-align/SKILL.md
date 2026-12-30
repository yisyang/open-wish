---
name: ow-align
description: Establish or reassess architecture for substantive OW work, from a greenfield first slice to evolving an existing product. Align the working design with all current needs using code-grounded trade-offs. Honor OW opt-outs and plan-only scope.
---

# Align

Load `ow-core`, then read `openwish/policy.md` and the affected code and tests.

- **Direct:** run `ow context`; apply steps 1–4, 6 and 7 in the session. Write no
  Approach.
- **Managed:** run `ow context C-001` and read the change; apply every step.

1. **Know the constraints.** Every current need binds, including delivered ones,
   as do the engineering requirements the project policy links. Inspect affected modules, interfaces, consumers, tests and operational limits.
   Use `ow graph N-001 --json` and `ow trace N-001` to find related intent and the
   checks protecting it; neither proves that unlinked needs are unaffected.
2. **Separate conflict from difficulty.** Distinguish intent that truly conflicts
   from an implementation that cannot yet satisfy compatible needs. Adapt the
   solution; never quietly weaken acceptance. Ask for a decision (A/B/C) only for a
   real conflict.
3. **Assess** the affected paths with the Architecture rubric below. Compare keeping
   the current structure with the smallest useful improvement, citing actual code,
   tests or operational constraints.
4. **Test against future constraints** (below) whenever the work creates or reshapes
   something hard to change later.
5. **Write the working design** in the change's Approach: the decisions an
   implementer could not read from the needs and the code (responsibilities and data
   ownership, dependency direction, where effects happen, the alternatives that
   matter). It records decisions, not the code in prose, and fits about a page
   (`ow check` warns past a few). Detail precise enough to be code, such as a
   schema, type or signature other work builds on, is written as that code in a
   first task; the rest is the implementer's to design. A design that keeps growing
   hides an undecided rule (ask) or a change to split (Right-size delivery in
   `ow-propose`).
   - Greenfield: a conventional minimal layout and one representative end-to-end
     slice; add boundaries when behavior demands them.
   - Later asks: look for duplicated rules, scattered responsibilities and effects
     leaking into decisions; evolve only the affected structure.
6. **Plan what survives.** Decide where non-obvious rationale will live (a module
   header, a boundary README, a nearby comment) so the change can be deleted later.
7. **Continue** to `ow-plan`. A material intent revision returns to `ow-propose`.

## Architecture rubric

Use these questions proportionately in alignment, onboarding and review. A useful
finding connects **observation → consequence → improvement → verification**.

| Question | Good signs | Friction to investigate |
| --- | --- | --- |
| Can a maintainer find behavior? | Domain names, clear entry points, accurate module headers and boundary READMEs | Generic helpers, hidden dispatch, headers that no longer match the code |
| Does each rule have one owner? | Changing a rule stays local, in code and in docs | Duplicated decisions; one responsibility spread across modules; docs restating rule values by hand |
| Does each kind of content have one obvious home? | A new instance (a region, product, screen or route) lands beside its siblings and runs through the same path, so structure guides the next author | One action with a path per area or variant; shared plumbing kept under one feature's folder |
| Are dependencies explicit? | Clear direction, data ownership and contracts | Cycles, hidden globals, leaking internals |
| Does each piece of state have one owner? | Every value a screen shows has one named owner (server, client cache, component or layout container), and the design says how a reply, a rejection and a retried or out-of-order reply reach it | Per-path flags guarding asynchronous reads; a client state machine that grows with each fix; corrections that move state between components |
| Can decisions run without effects? | Pure calculations and transitions with explicit inputs | Business rules that need network, database, clock or environment |
| Do tests check intent? | Small, fast checks of outcomes and invariants | Snapshots of incidental output, private-call assertions |
| Does complexity earn its cost? | Boundaries serve current behavior | Speculative frameworks, layers, arbitrary file splits |
| Will deleting the change lose understanding? | Code, tests and nearby rationale explain the behavior | The change's plan is the only map |
| Is outside input given a meaning? | Each boundary decides what missing, empty, untrimmed and out-of-range values mean, start and end of a range included | A null or an absurd number that reaches a rule or a query |
| Is running cost proportionate? | Idle work near zero; reads use snapshots, not writers' locks; payloads sized to the view; logs record changes | Fixed-interval full-state polling, locks on read paths, unbounded payloads, a log line per idle poll or tick |
| Can dense rules be checked before they are wired? | Rule-heavy logic (money, scheduling, scoring) runs as pure functions whose tests replay the rule doc's worked examples | Rules first exercised through UI or database; worked examples nobody recomputed |

## Future constraints

Foundational designs (persisted data models, identities and ownership, money and
permission rules, public or cross-component interfaces) are built early and carry
every later need. Read the current needs this work does not deliver, including
those no change covers yet, and ask of each relevant one: **what would we have to
change when it arrives, and what happens to existing data?** For each material
answer choose one, and say which in the Approach:

- **Preserve the constraint now** when that is cheap: a seam, a field, an owner
  list instead of a single owner. Do not build the later feature.
- **Resolve it first** when the answer changes this shape: ask, or add an
  investigation, before the commitment (Commit progressively in `ow-plan`).
- **Record an affordable evolution path** when changing later is cheap: the
  migration or extension it would take, and why existing data survives it.

## Design for cost

When speed, capacity or running cost is the ask, or a design adds recurring work:

1. **Measure real work** at two sizes. Cost that grows with history or everyone's data is
   usually the design.
2. **Follow the whole workflow** until everything is quiet: every call, write, timer, live
   update and refetch, and what is done twice.
3. **Hard need or flexible want?** Ask it of each costly part, such as exactness or
   instant updates; the human decides what users would notice.
4. **Remove before speeding up,** in one design whose first task tests its main
   assumption. A new path that can fall back to the old one reports it; otherwise results
   look right while the cost stays.
5. **No third patch** for one cost: return to step 1.

**Effects.** Prefer pure functions for decisions, validation, transformations and
state transitions. Pass time, randomness, configuration and external results in
explicitly, and keep I/O and mutation at identifiable boundaries.

**Orientation comments.** A module header states, in a line or two, what the module
owns and any non-obvious rule or boundary. A README belongs only at major boundaries
(top-level packages, services, plugin roots): responsibilities, entry points,
dependency direction, invariants and how to run its checks. Keep IDs, statuses and
dates out of both; they go stale. A wrong header is worse than none.
