# Support Desk Reference Lookup and Saved Drafts

## Implemented

### Evidence-backed drafts
`lookup_references` supplies the agent with versioned Boardlight v1 documentation packaged in the wheel and container. Each generation permits up to two lookups, with up to four sources per lookup. The application checks citation references, but those checks do not prove that a source supports a claim. FastAPI returns an unreviewed draft with evidence or an explicit evidence gap. When evidence is insufficient, the current response explains the gap, gives a concrete next step, and returns an empty evidence list. An earlier live smoke test returned an evidence gap for the refund question and listed the plan and upgrade sources it had inspected. Those sources did not establish whether a separate refund policy existed.

### Durable attempts and owner-scoped reopening
PostgreSQL records a started attempt in a short transaction before inference, then records the terminal outcome in a separate transaction. No database transaction stays open during the model call. Successful attempts save the draft and versioned evidence; failures store a stable category rather than raw provider errors. A process interruption can leave an attempt marked started. The authenticated operator can page through and reopen only their own saved questions, drafts, and evidence in Streamlit, without another model call.

### Idempotency and retries
The client submission UUID is the idempotency key. An exact repeat of the authenticated submission replays its stored terminal outcome without calling the model again; reuse with different input is rejected. An explicit retry uses a new submission UUID, names a failed, timed-out, or cancelled attempt, and stays under the original interaction. Each attempt can have only one direct retry, which records its own model identity and timestamps.

## Planned

Automatic purge scheduling is planned. Interactions and their attempts already become eligible for deletion 30 days after initial acceptance.

## Source files

- `README.md`
- `DESIGN.md`
- `docs/decisions/0005-persist-generation-attempts-around-model-calls.md`
- `docs/learning/slice-1.8.md`
