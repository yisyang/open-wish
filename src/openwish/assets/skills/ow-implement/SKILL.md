---
name: ow-implement
description: Implement authorized OW work, directly or by executing or resuming a change's tasks, continuing independent work through verification and review. Honor OW opt-outs.
---

# Implement

Load `ow-core` and read `openwish/policy.md`. Confirm the conversation authorizes implementation;
readiness does not, and an empty `confirmed_at` does not withhold it. Use an active
change that covers the ask.

- **Direct:** run `ow context`; apply steps 3, 4, 6, 7 and 8 without `ow task`
  commands or change notes. If coordination needs appear, apply Promote direct
  work in `ow-plan`.
- **Managed:** run `ow context C-001 --linked` (Keep context small in `ow-core`),
  read the change's approach, and apply every step.

1. **Resume safely.** Verify prerequisite capabilities in the repository. On
   resumption, changed scope or a revised predecessor, apply Reconcile the plan in
   `ow-plan`; plan a change without tasks first (Plan a candidate).
2. **Pick ready work** in list order. Read its acceptance and motivating needs,
   retrieve the rule files `ow context` lists (it does not load them), and inspect
   the code. If finishing would require inventing product policy, resolve that
   first (Task sizing in `ow-plan`). Run `ow task C-001/T-001 in-progress`.
   **Compare the task with the code before building.** If it names something that is not
   there, breaks a need, or a clearly smaller design gives the same result, do not build
   it as written. In a coordinated round, object to the coordinator with file, line and
   your design; alone, correct the task (Reconcile the plan in `ow-plan`). Ready
   investigations in other changes are planning: take them too, within the
   in-flight limit of Discover ahead of delivery in `ow-plan`. Each ends with
   findings in their retained home, or `blocked` with its question.
3. **Implement** the smallest coherent solution that preserves current needs and
   existing user work. Follow the repository's structure and the Architecture
   rubric in `ow-align`: pure decisions, effects at the edges, no speculative
   abstractions. Keep module headers and boundary READMEs accurate where you
   change responsibilities.
4. **Verify** with Strategic verification in `ow-plan`: run the checks the task's
   acceptance names and the tests of what you changed (Run what the change touches).
   Add a test only where the acceptance names one, or where a credible failure in
   what you changed has none; mention need IDs in need-level tests. Then
   `ow task C-001/T-001 done --evidence "what ran and what it showed"`. Manual
   observations need real evidence; fast-forward cannot supply them.
5. **Keep going.** Continue independent ready tasks around blocked or manual ones.
   Update the approach and remaining tasks as you learn; technical repairs within
   scope need no permission. If scope grows, apply Right-size delivery in
   `ow-propose`. Material intent changes need a decision.
6. **Preserve as you go.** Behavior goes in code, checks in tests, non-obvious
   rationale nearby. Keep material conditions, exceptions and units intact. Put
   approved unfinished detail in its retained home now. Note in the change where
   each material rule landed; the review's handoff will reuse it. Change notes hold
   decisions and their homes, not progress logs, run transcripts or failure history.
   **Keep requirements current.** Work that replaces a design rewrites every need
   criterion and doc that described the old one; changing a criterion's meaning
   beyond the accepted design needs a decision.
   **Leave nothing temporary.** Before a task is done, delete what only it needed:
   probes, one-off scripts and fixtures, debug output, and checks written to
   diagnose a failure or to show a reviewer. What stays is used by the product, by
   later work or by a documented procedure.
7. **Ask only when blocked.** When only human blockers remain, explain the need and
   outcome, then ask A/B/C questions. Never discard
   unfinished work to look complete.
8. **Review.** When work is complete, continue into `ow-review` without asking. A
   worker in a coordinated round submits and reports instead (`ow-coordinate` step 3).

## Diagnose before retrying

After a second failure that looks alike, stop editing. Read the failing log and the
diff yourself; a summary repeats its author's assumption. Ask in this order:

1. **Is it still what the human asked for?** If not, drop it.
2. **What fails:** the product, the test's setup, its expectation, a temporary probe, the
   design, or a new path that quietly falls back to the old one? Delete a test that would
   catch nothing credible.
3. **What is the smallest piece** that shows the cause? Repeat only that step, on joined
   code when several parts meet there.

Write the cause and what supports it before the next edit. With a known cause and
unchanged intent, go on. A design cause goes to Reconcile the plan in `ow-plan`; a cause
met before gets a prevention, not another patch: in a round through Learn from the round
in `ow-coordinate`, otherwise as a recurring lesson (`ow-review` step 7).

Lead updates with **need → outcome → evidence**; task IDs support, not replace, that.
