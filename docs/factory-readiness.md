# OpenWish in an L4 software factory

Use OW to carry intent from triage through review. The factory can authorize
delivery without a human verifier for a defined set of changes. Define that
scope in protected, versioned policy, including eligible repositories and paths,
required verification, and rollback conditions. Stop the affected change when
authority or required evidence is missing. Start with reversible work that can
be verified automatically. [ASDLC levels of autonomy](https://asdlc.io/concepts/levels-of-autonomy/)

## Context and memory

Current needs, referenced rules and project policy define the work. Read their
current versions from the authorized repository revision. Retrieved summaries,
tickets, past runs and lessons can supply leads. When a lead affects a decision,
check it against its source. It cannot grant access, change acceptance criteria,
or waive verification.

| Stage | Retrieve when needed | Record for the factory |
| --- | --- | --- |
| Triage | Relevant needs, affected areas and related incidents | Scope decision, need IDs and unresolved blockers |
| Specification and planning | Canonical rules, interfaces and relevant past decisions | Source revisions and the basis for material choices |
| Implementation | Linked needs, repository conventions and applicable lessons | Candidate revision and references to context that affected implementation |
| Review and verification | Current needs, changed behavior and independent checks | Findings, check results and a fresh OW handoff |

Use `ow context` for authoritative OW records and `ow trace` to locate checks by
need ID. Fetch a small set of relevant sources per stage. A stage can proceed
without optional recall when its required sources are available. Keep full
transcripts out of routine context.

The factory owns the memory service, retention and access control. An adapter
can use Cognee or another backend. Scope reads by repository and stage and
verify access at the service. Keep raw runs, candidate lessons and promoted
lessons distinct. Attach a source and revision to retrieved records and allow
revocation. Keep secrets and hidden verification scenarios out of shared memory.
Run session distillation on curated inputs into a staging collection before
promotion. [Cognee memory operations](https://github.com/topoteretes/cognee#how-cognee-works) ·
[OWASP memory and context poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/)

## Machine acceptance

1. Set `"factory_closure": true` in `openwish/config.json`, under the same
   protection as factory policy; the setting is off by default, and changing it
   makes pending reviews stale. Use managed delivery for factory changes. In a
   factory-controlled checkout,
   commit the candidate, record its passing OW review, and run
   `ow factory-handoff C-001`. The worktree must be clean outside
   `openwish/changes/`. Keep ignored data that could affect verification out of
   the checkout, and serialize writes to its OW records.
2. The factory records the handoff with its repository and run IDs and correlates
   its stage traces and context references. An independent verifier runs the
   protected checks on the exact candidate commit. Use deterministic checks
   where possible and isolated holdout scenarios for behavior that needs them.
   Keep both the scenarios and their transcripts inaccessible to implementers.
3. The factory authenticates the verifier, checks the verdict, revision and
   handoff digest, and applies the pinned policy. Write the decision and evidence
   to durable storage before closing. The factory's authorized caller runs
   `ow close C-001 --by factory --decision /path/to/decision.json`. Then clean
   disposable records once their useful knowledge and audit references are retained.

The handoff JSON contains `format` (1), `change`, the full Git commit in
`candidate`, `affected` and `unaffected` need IDs, `checks` from the OW review,
and `review_sha256` and `handoff_sha256`. Use the exported handoff digest verbatim.
The decision JSON has seven fields. Copy `candidate` and `handoff_sha256` from
that handoff. Set `verdict` to `accept`. Use a versioned policy reference in
`policy`, the authenticated verifier's identity in `verifier`, and durable record
references in `evidence` and `decision`.

OW checks the decision's shape and its match to the current fresh review and
candidate. The caller must authenticate the decision outside OW. Keep the trusted
caller, verifier credentials, release permissions and policy out of worker reach.
Use the protected decision record as the authority to merge or deploy the exact
verified revision. A changed integration commit needs new verification. OW
closure is local workflow provenance. An identical decision can be retried before
cleanup. [ASDLC provenance](https://asdlc.io/concepts/provenance/) ·
[StrongDM holdout scenarios](https://factory.strongdm.ai/)

## Improve the factory

Have review or verification submit candidate lessons with the failure observed,
supporting trace, scope and a reproducible check. Keep those observations separate
from product intent. For example, a recurring duplicate event on retry can lead
to a retrieval hint for the provider's idempotency rules. A validated hint may
be promoted without changing the product's definition of a successful sync.

Replay representative failures and compare the candidate with the current setup
on independent holdouts. Promote eligible scoped memory or workflow changes
under a protected policy, monitor their effect, and retain a known-good version
for rollback. Measure escaped regressions and acceptance failures alongside cost
and cycle time. A worker can propose changes to permissions, product intent,
promotion rules or holdouts through a separate governed path. Its proposals
cannot modify the controls used to judge them.
[ASDLC agent optimization loop](https://asdlc.io/patterns/agent-optimization-loop/)
