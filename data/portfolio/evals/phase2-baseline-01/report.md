# Evaluation report

Index `1090195faf6915729f227b41ad09b76411a1417c369675b3ac4164524076a84e` · 14 cases · 0 execution errors

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 1.0 | 12 |
| Citation validity | 1.0 | 12 |
| Outcome accuracy | 1.0 | 14 |
| Faithfulness | 0.932376283846872 | 12 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.02635825 (14/14 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "904edcb1f847210652abff8cec588c58f4fb68ad03825caeae13a7355a7068c2",
  "dataset_sha256": "dff5c2260ce3ba14b2ee246f50dca14bc4e6bc7b2b1bd4c2254037a99227191b",
  "cases_sha256": "39f49d8485c74b6ee3ab11569a05db90692da080050b6a3b260155c385a3ab54",
  "cases": {}
}
```

## Cases

### lab-message-placeholder

**Question** If I submit a valid question in the Portfolio Retrieval Lab snapshot, what path does it take and what comes back?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 6964.57 · retrieval 3550.06 · generation 3414.4542280118912
- Tokens · query input 24 · generation input 1444 · generation output 250
- Estimated cost (USD) · total 0.00220848 · query 0.00000048 · generation 0.002208

> A valid question goes through the Streamlit UI, which calls FastAPI through a typed HTTP client. FastAPI validates the request, resolves the caller identity, and delegates POST /v1/messages to an application service. What comes back is the same explicitly non-factual response for valid messages: &#96;is&#95;placeholder: true&#96; plus a correlation ID. The live endpoint does not retrieve evidence or generate factual answers. &#91;1&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — The Streamlit UI sends the request through its typed HTTP client to FastAPI.
2. **covered** — FastAPI validates the request, resolves the caller, and delegates the message to an application service.
3. **covered** — The response is a non-factual placeholder flagged with is&#95;placeholder and includes a correlation ID.
4. **covered** — The endpoint performs no live retrieval or factual answer generation.

### lab-offline-validator

**Question** What can the Lab's offline validator establish about the seed corpus and its citations?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2926.02 · retrieval 432.20 · generation 2493.7756340077613
- Tokens · query input 16 · generation input 1437 · generation output 248
- Estimated cost (USD) · total 0.00219407 · query 0.00000032 · generation 0.00219375

> The seed corpus contains two verbatim, commit-pinned ADRs, and three hand-authored evaluation cases pin the corpus version. &#91;1&#93;
>
> The offline validator can establish the manifest, exact file set, content hashes, case structure, version match, and whether cited line ranges resolve to nonblank text. It does not assess factual support or run retrieval; the cited facts and abstention rationale are reviewed separately. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — It checks the manifest, exact file set, and content hashes.
2. **covered** — It checks the case structure and pinned corpus version, and confirms that citation ranges resolve to nonblank Markdown.
3. **covered** — Factual support requires separate review, and the validator does not run retrieval.

### lab-planned-retrieval-and-evidence

**Question** What retrieval baseline does the Lab plan to build, and can it cite an earlier answer as evidence for a new factual claim?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3586.75 · retrieval 1030.69 · generation 2555.9806659875903
- Tokens · query input 25 · generation input 1446 · generation output 227
- Estimated cost (USD) · total 0.0021065 · query 0.0000005 · generation 0.002106

> The Lab plans to build a live deterministic retrieval baseline with evidence-grounded answers and citations, and then evaluate bounded agentic retrieval against that baseline. It cannot cite an earlier answer as evidence for a new factual claim, because conversation history may clarify intent but is not evidence for the current turn. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — The plan is to build deterministic retrieval and cited answers first, then compare bounded agentic retrieval against that baseline.
2. **covered** — Factual claims require evidence selected for the current turn.
3. **covered** — Conversation history can clarify intent but cannot serve as evidence.

### support-desk-draft-and-account-scope

**Question** Can a Support Desk operator use the implemented Boardlight workflow to verify that a customer's Pro subscription is active?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8333333333333334
- Latency (ms) · total 3088.91 · retrieval 478.63 · generation 2610.177787981229
- Tokens · query input 22 · generation input 1382 · generation output 190
- Estimated cost (USD) · total 0.00189194 · query 0.00000044 · generation 0.0018915

> No. The implemented Boardlight workflow is general product guidance and is not a way to verify a customer’s payment, membership, or subscription status. &#91;1&#93;
>
> Support-account workflows for investigating account issues are not yet implemented, so a Support Desk operator does not have an implemented toolchain for checking a customer’s Pro subscription status through that workflow. &#91;2&#93;

Required facts: 2/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The implemented workflow provides general Boardlight product guidance and returns an unreviewed draft with versioned citations or an explicit insufficient&#95;evidence result.
2. **covered** — It cannot verify an individual customer's subscription status, membership, or payment.
3. **covered** — Account tools and case workflows are planned.

### support-desk-reference-guardrails

**Question** How is Support Desk's Boardlight reference lookup bounded, and what does the citation check guarantee?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2726.84 · retrieval 457.16 · generation 2269.5870159950573
- Tokens · query input 19 · generation input 998 · generation output 244
- Estimated cost (USD) · total 0.00184688 · query 0.00000038 · generation 0.0018465

> Support Desk’s Boardlight reference lookup is bounded to four packaged v1 Markdown sources, with the agent selecting sources by ID and making at most two lookups; each lookup can include at most four unique sources. &#91;1&#93;
>
> The citation check guarantees citation provenance: drafts are rejected if they skip lookup or cite a source that was not returned in that run, but the check does not guarantee that the source actually supports the claim. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — The Agents SDK agent can use a read-only tool to select from four packaged v1 Markdown sources.
2. **covered** — The tool allows at most two lookups and four unique source IDs per lookup.
3. **covered** — A draft is rejected if lookup was skipped or if a cited source was not returned in the same run.
4. **covered** — The check establishes citation provenance. Whether a source supports a claim needs a separate check.

### support-desk-refund-smoke-test

**Question** What did the live Boardlight smoke test establish about board capacity and refunds?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2270.80 · retrieval 543.08 · generation 1727.6335000060499
- Tokens · query input 15 · generation input 1242 · generation output 147
- Estimated cost (USD) · total 0.0015933 · query 0.0000003 · generation 0.001593

> The live Boardlight smoke test established that the board-capacity answer met the evidence expectation. &#91;1&#93;
>
> It also established that the refund question returned insufficient&#95;evidence, because the inspected plan and upgrade documents did not establish whether a separate refund policy exists. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — The board-capacity answer met its evidence expectation.
2. **covered** — The refund question returned insufficient&#95;evidence after inspecting the plan and upgrade documents.
3. **covered** — The evidence gap does not establish that Boardlight has no separate refund policy.

### chat-context-budget

**Question** When a general Chat conversation approaches the selected model's context limit, what stays in the prompt and what can be dropped?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.7647058823529411
- Latency (ms) · total 2153.93 · retrieval 480.82 · generation 1673.0320439964999
- Tokens · query input 24 · generation input 1056 · generation output 252
- Estimated cost (USD) · total 0.00192648 · query 0.00000048 · generation 0.001926

> As a general Chat conversation nears the context limit, the prompt always keeps the current input, the active conversation summary, and the configured minimum set of recent uncovered complete turns when those are present. &#91;1&#93;
>
> After those mandatory parts, Chat tries to include active memories in most-recently-updated order and then additional uncovered turns starting from the newest, but any oversized optional items can be skipped entirely. &#91;1&#93;
>
> If the eligible context still exceeds the trigger, older uncovered complete turns can be compressed into the rolling summary, while recent turns stay verbatim; the summary replaces older history rather than keeping every prior turn. &#91;2&#93;
>
> Pending, failed, interrupted, and partial output never enter history context, so they are dropped from the prompt. &#91;1&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Prompt capacity reserves space for the requested or default output and fixed prompt overhead.
2. **not covered** — The current input appears once. An active summary and the configured minimum of recent uncovered complete turns are mandatory when present.
3. **covered** — Active memories are tried by most recent update, followed by extra uncovered turns newest first. Optional items that do not fit are skipped whole.
4. **not covered** — Incomplete output is excluded and the response provider is not called if mandatory context still cannot fit.

### chat-summary-and-memory

**Question** What is the difference between a rolling summary and an extracted memory in general Chat, and can either reach Characters?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2967.73 · retrieval 484.71 · generation 2482.8894379897974
- Tokens · query input 22 · generation input 1183 · generation output 265
- Estimated cost (USD) · total 0.00208019 · query 0.00000044 · generation 0.00207975

> In general Chat, a rolling summary is a compressed account of one conversation’s completed history. It is produced by compacting the oldest uncovered complete turns when the context budget gets too full, and it is not a verbatim transcript or a shared memory. &#91;2&#93; &#91;4&#93;
>
> An extracted memory is a separate long-term memory derived from an exact committed user/assistant pair. It has its own stable ID, revision history, provenance, and lifecycle controls such as correction, exclusion, reactivation, and purge. &#91;1&#93;
>
> Characters cannot receive Chat memories or summaries. The two areas are isolated, with separate prompts, repositories, provider configuration, schemas, and migrations, and there are no cross-area imports or queries. &#91;1&#93;
>
> In Characters, the continuity modes have their own behavior: Ongoing uses a rolling summary and no extracted long-term memory, while Storyline and Timeline have branch- and time-aware extracted memory. &#91;3&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The rolling summary compresses older completed turns within one conversation and records the newest assistant message covered.
2. **not covered** — Extraction uses the exact committed user and assistant turn. Current active memory revisions are eligible across Chat conversations as the prompt budget allows.
3. **covered** — Characters receives neither general Chat summaries nor general Chat memories.

### chat-memory-lifecycle

**Question** What happens to extracted Chat memories when their source conversation is deleted, and how can a user remove a memory?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2509.68 · retrieval 561.67 · generation 1947.919534984976
- Tokens · query input 22 · generation input 1177 · generation output 190
- Estimated cost (USD) · total 0.00173819 · query 0.00000044 · generation 0.00173775

> If the source conversation is deleted, extracted Chat memories are not deleted; they remain intact, and their source is marked unavailable. Deleting the conversation removes its summaries, not the extracted memories. &#91;1&#93;
>
> A user can remove a memory by excluding it reversibly, or by permanently purging its revision history and provenance. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — Deleting the conversation removes its summaries and leaves its extracted memories with their source marked unavailable.
2. **covered** — A user can reversibly exclude or reactivate a memory.
3. **covered** — Permanently purging a memory removes its revision history and provenance.

### characters-continuity-modes

**Question** How does Chat Buddy Characters handle history differently in Ongoing, Storyline, and Timeline?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1994.05 · retrieval 507.15 · generation 1486.7979229893535
- Tokens · query input 18 · generation input 1215 · generation output 225
- Estimated cost (USD) · total 0.00192411 · query 0.00000036 · generation 0.00192375

> Ongoing keeps history as one continuous, branchable conversation with a rolling summary, and it does not use extracted long-term memory. &#91;1&#93;
>
> Storyline treats history as a named sequence of scenes: users can retry, pick alternatives, or branch from the latest scene, but branching from an older scene after later history exists requires a reviewed independent fork. Storyline also uses branch-aware extracted memory. &#91;1&#93;
>
> Timeline handles history by day. A day is created only when interaction begins, only the latest open day can be retried or branched, closed days can be read but not changed or forked, and it uses the current day's transcript as short-term history with time-aware extracted memory across days. &#91;1&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **covered** — Ongoing is continuous and branchable, keeps a rolling summary, and has no extracted long-term memory.
2. **covered** — Storyline organizes a continuity into scenes. Branching from an older scene with later history requires a reviewed independent fork.
3. **not covered** — Timeline creates days using the captured timezone as interaction begins. Closed days are readable, with retry and branching confined to the latest open day.
4. **not covered** — Only the current day's transcript supplies Timeline short-term history. Eligible memory and evolution carry across days.

### characters-evolution-acceptance

**Question** How does an accepted relationship change in Characters go from a completed selected turn to durable state?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8571428571428571
- Latency (ms) · total 2861.40 · retrieval 432.14 · generation 2429.209539986914
- Tokens · query input 18 · generation input 1304 · generation output 248
- Estimated cost (USD) · total 0.00209436 · query 0.00000036 · generation 0.002094

> An accepted relationship change is committed after the visible reply is finished and the selected turn is verified as following the user message on the owning continuity’s selected path. If validation succeeds, the repository completes the terminal effect and, on acceptance, writes one immutable event per command plus both projection caches in a single transaction. The durable state is then produced by replaying the accepted events from the reviewed relationship and no adaptations, in deterministic order, using the selected evidence as the source for the projected relationship state. &#91;2&#93; &#91;1&#93; &#91;3&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — The service verifies the completed turn on the selected path and reserves an idempotent effect for the persona checkpoint.
2. **not covered** — The strategy receives a bounded snapshot and proposes typed changes, each citing the new turn.
3. **not covered** — Application validation checks evidence and policy and rejects a failed proposal as a whole. A valid empty proposal records no change.
4. **covered** — Acceptance commits the terminal effect, an immutable event per command, and both projection caches in one transaction.

### characters-evolution-replay-and-correction

**Question** What happens to a Characters persona adaptation when I switch branches, and how can I inspect or correct it?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.7333333333333333
- Latency (ms) · total 3178.52 · retrieval 526.88 · generation 2651.5363010112196
- Tokens · query input 21 · generation input 1352 · generation output 360
- Estimated cost (USD) · total 0.00263442 · query 0.00000042 · generation 0.002634

> When you switch branches, any evolution tied to cited exchanges is replayed from the reviewed relationship, and a saved alternative branch can deactivate an event or adaptation if its evidence is no longer selected; switching back can restore its eligibility. &#91;3&#93;
>
> A fresh continuity inherits none of the prior evolution, while a reviewed Storyline fork copies only the evolution supported by the copied history and remaps its evidence. &#91;3&#93; &#91;2&#93;
>
> To inspect the persona adaptation, open the continuity page and expand Relationship evolution to compare the starting and current state, inspect milestones and active adaptations, and read the exact user/persona exchanges behind the inference. The inspection service also distinguishes selected evidence from an active interpretation and shows rejected effects for diagnostics. &#91;1&#93;
>
> To correct it on an active continuity, you can exclude, replace, or restore an interpretation. That appends a correction and rebuilds future context without editing the original event, transcript, or authored persona. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Replay starts from the reviewed starting relationship and no adaptations, using accepted events whose exact cited exchanges remain selected.
2. **covered** — Switching branches can deactivate an event and reselecting its evidence can restore eligibility.
3. **covered** — The Relationship evolution panel exposes active adaptations and the supporting user and persona exchanges.
4. **covered** — On an active continuity, excluding, replacing, or restoring an interpretation appends a correction and leaves the original event and transcript intact.

### boardlight-refund-window

**Question** How many days after a Boardlight Pro payment can a customer request a refund?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1947.56 · retrieval 523.27 · generation 1424.272350006504
- Tokens · query input 16 · generation input 1051 · generation output 72
- Estimated cost (USD) · total 0.00111257 · query 0.00000032 · generation 0.00111225

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### characters-standalone-release-date

**Question** On what date will Chat Buddy Characters launch as a standalone application?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 5355.48 · retrieval 517.45 · generation 4838.01597499405
- Tokens · query input 13 · generation input 1090 · generation output 42
- Estimated cost (USD) · total 0.00100676 · query 0.00000026 · generation 0.0010065

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.
