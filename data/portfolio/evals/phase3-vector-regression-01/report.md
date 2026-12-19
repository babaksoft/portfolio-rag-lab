# Evaluation report

Index `1090195faf6915729f227b41ad09b76411a1417c369675b3ac4164524076a84e` · 14 cases · 0 execution errors

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 1.0 | 12 |
| Citation validity | 1.0 | 12 |
| Outcome accuracy | 1.0 | 14 |
| Faithfulness | 0.9901620370370371 | 12 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.02629525 (14/14 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "104845e38d29815a73e775f36cd3dd389805bb1948df61d73d5150e34eb6e4ad",
  "dataset_sha256": "dff5c2260ce3ba14b2ee246f50dca14bc4e6bc7b2b1bd4c2254037a99227191b",
  "cases_sha256": "ba5f72af151a316a1742091ca25a95f50ffab5d3a56acdeb45d720977e316ff1",
  "cases": {}
}
```

## Cases

### lab-message-placeholder

**Question** If I submit a valid question in the Portfolio Retrieval Lab snapshot, what path does it take and what comes back?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 7508.09 · retrieval 3635.06 · generation 3872.959600063041
- Tokens · query input 24 · generation input 1444 · generation output 257
- Estimated cost (USD) · total 0.00223998 · query 0.00000048 · generation 0.0022395

> A valid question is entered in the Streamlit UI, which sends it through a typed HTTP client to FastAPI rather than talking directly to the database or model providers. FastAPI validates the request, resolves the caller’s identity, and delegates POST /v1/messages to an application service. &#91;1&#93;
>
> What comes back is the same explicitly non-factual response for valid messages: it includes is&#95;placeholder: true and a correlation ID. The live endpoint does not retrieve evidence or generate factual answers. &#91;1&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — The Streamlit UI sends the request through its typed HTTP client to FastAPI.
2. **covered** — FastAPI validates the request, resolves the caller, and delegates the message to an application service.
3. **covered** — The response is a non-factual placeholder flagged with is&#95;placeholder and includes a correlation ID.
4. **covered** — The endpoint performs no live retrieval or factual answer generation.

### lab-offline-validator

**Question** What can the Lab's offline validator establish about the seed corpus and its citations?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2314.43 · retrieval 351.45 · generation 1962.9020140273497
- Tokens · query input 16 · generation input 1437 · generation output 170
- Estimated cost (USD) · total 0.00184307 · query 0.00000032 · generation 0.00184275

> The Lab’s offline validator can establish that the seed corpus matches the expected manifest and exact file set, that the content hashes and case structure are correct, that the corpus version matches, and that the cited line ranges resolve to nonblank text. It does not determine whether the citations factually support the answers or run retrieval. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — It checks the manifest, exact file set, and content hashes.
2. **covered** — It checks the case structure and pinned corpus version, and confirms that citation ranges resolve to nonblank Markdown.
3. **covered** — Factual support requires separate review, and the validator does not run retrieval.

### lab-planned-retrieval-and-evidence

**Question** What retrieval baseline does the Lab plan to build, and can it cite an earlier answer as evidence for a new factual claim?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2550.62 · retrieval 409.71 · generation 2140.863267937675
- Tokens · query input 25 · generation input 1446 · generation output 254
- Estimated cost (USD) · total 0.0022280 · query 0.0000005 · generation 0.0022275

> The Lab plans to build a live deterministic retrieval baseline with evidence-grounded answers and citations, and then compare bounded agentic retrieval against it. It cannot cite an earlier answer as evidence for a new factual claim; only evidence selected for the current turn counts, while conversation history may clarify intent but is not evidence. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — The plan is to build deterministic retrieval and cited answers first, then compare bounded agentic retrieval against that baseline.
2. **covered** — Factual claims require evidence selected for the current turn.
3. **covered** — Conversation history can clarify intent but cannot serve as evidence.

### support-desk-draft-and-account-scope

**Question** Can a Support Desk operator use the implemented Boardlight workflow to verify that a customer's Pro subscription is active?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1824.28 · retrieval 327.89 · generation 1496.3388880714774
- Tokens · query input 22 · generation input 1382 · generation output 167
- Estimated cost (USD) · total 0.00178844 · query 0.00000044 · generation 0.001788

> No. The implemented Boardlight workflow is described as general product guidance, and it is explicitly not verification of a customer’s payment, membership, or subscription status. &#91;1&#93;
>
> The support desk account tools, saved-interaction browsing, and case workflows are not yet implemented, so the planned support-desk functions needed to investigate account issues are unavailable. &#91;2&#93;

Required facts: 2/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The implemented workflow provides general Boardlight product guidance and returns an unreviewed draft with versioned citations or an explicit insufficient&#95;evidence result.
2. **covered** — It cannot verify an individual customer's subscription status, membership, or payment.
3. **covered** — Account tools and case workflows are planned.

### support-desk-reference-guardrails

**Question** How is Support Desk's Boardlight reference lookup bounded, and what does the citation check guarantee?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2000.67 · retrieval 341.09 · generation 1659.5359770581126
- Tokens · query input 19 · generation input 998 · generation output 197
- Estimated cost (USD) · total 0.00163538 · query 0.00000038 · generation 0.001635

> Support Desk’s Boardlight reference lookup is bounded to a read-only &#96;lookup&#95;references&#96; tool over four packaged v1 Markdown sources, with at most two lookups and four unique sources per lookup. The citation check guarantees provenance: the application rejects drafts that skip lookup or cite a source not returned in that run, but it does not guarantee that the cited source actually supports the claim. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — The Agents SDK agent can use a read-only tool to select from four packaged v1 Markdown sources.
2. **covered** — The tool allows at most two lookups and four unique source IDs per lookup.
3. **covered** — A draft is rejected if lookup was skipped or if a cited source was not returned in the same run.
4. **covered** — The check establishes citation provenance. Whether a source supports a claim needs a separate check.

### support-desk-refund-smoke-test

**Question** What did the live Boardlight smoke test establish about board capacity and refunds?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2036.11 · retrieval 311.74 · generation 1724.3275409564376
- Tokens · query input 15 · generation input 1242 · generation output 168
- Estimated cost (USD) · total 0.0016878 · query 0.0000003 · generation 0.0016875

> The live Boardlight smoke test established that the board-capacity answer met the evidence expectation, while the refund question returned insufficient&#95;evidence. &#91;1&#93;
>
> It also showed that the refund answer cited the plan and upgrade documents it inspected, but those documents did not establish whether a separate refund policy exists. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — The board-capacity answer met its evidence expectation.
2. **covered** — The refund question returned insufficient&#95;evidence after inspecting the plan and upgrade documents.
3. **covered** — The evidence gap does not establish that Boardlight has no separate refund policy.

### chat-context-budget

**Question** When a general Chat conversation approaches the selected model's context limit, what stays in the prompt and what can be dropped?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1952.28 · retrieval 310.17 · generation 1642.053170944564
- Tokens · query input 24 · generation input 1056 · generation output 225
- Estimated cost (USD) · total 0.00180498 · query 0.00000048 · generation 0.0018045

> When a general Chat conversation gets close to the model’s context limit, the prompt keeps the current input exactly once, the active conversation summary, and the configured minimum number of recent uncovered complete turns. If there is room after that, Chat next tries active memories in most-recently-updated order and then additional uncovered turns from newest to oldest. &#91;1&#93; &#91;2&#93;
>
> Older uncovered complete turns can be compressed into the rolling summary once the eligible formatted context exceeds the trigger threshold, so those older turns no longer need to stay verbatim. Oversized optional items are skipped whole, and pending, failed, interrupted, and partial output never enter the history context. &#91;1&#93; &#91;2&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Prompt capacity reserves space for the requested or default output and fixed prompt overhead.
2. **covered** — The current input appears once. An active summary and the configured minimum of recent uncovered complete turns are mandatory when present.
3. **covered** — Active memories are tried by most recent update, followed by extra uncovered turns newest first. Optional items that do not fit are skipped whole.
4. **not covered** — Incomplete output is excluded and the response provider is not called if mandatory context still cannot fit.

### chat-summary-and-memory

**Question** What is the difference between a rolling summary and an extracted memory in general Chat, and can either reach Characters?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1955.21 · retrieval 316.66 · generation 1638.4975879918784
- Tokens · query input 22 · generation input 1183 · generation output 225
- Estimated cost (USD) · total 0.00190019 · query 0.00000044 · generation 0.00189975

> In general Chat, a rolling summary is a compressed account of one conversation’s completed history that replaces older covered turns when context grows too large, while an extracted memory is a separate long-term memory created from an exact committed user/assistant pair, with its own stable ID, revision history, and provenance. &#91;1&#93; &#91;2&#93;
>
> Neither rolling summaries nor Chat extracted memories can reach Characters; Characters never receives Chat memories or summaries, and the two areas are isolated with separate prompts, repositories, schemas, and no cross-area imports or queries. &#91;1&#93;
>
> The Characters area has its own continuity modes and can use extracted memory within those modes, but that is separate from Chat’s memories and summaries. &#91;3&#93; &#91;1&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The rolling summary compresses older completed turns within one conversation and records the newest assistant message covered.
2. **not covered** — Extraction uses the exact committed user and assistant turn. Current active memory revisions are eligible across Chat conversations as the prompt budget allows.
3. **covered** — Characters receives neither general Chat summaries nor general Chat memories.

### chat-memory-lifecycle

**Question** What happens to extracted Chat memories when their source conversation is deleted, and how can a user remove a memory?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1926.06 · retrieval 297.12 · generation 1628.8839540211484
- Tokens · query input 22 · generation input 1177 · generation output 189
- Estimated cost (USD) · total 0.00173369 · query 0.00000044 · generation 0.00173325

> If a source conversation is deleted, its summaries are removed, but any extracted memories remain intact and their source is marked unavailable. &#91;1&#93;
>
> A user can remove a memory by excluding it reversibly, or by permanently purging its revision history and provenance. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — Deleting the conversation removes its summaries and leaves its extracted memories with their source marked unavailable.
2. **covered** — A user can reversibly exclude or reactivate a memory.
3. **covered** — Permanently purging a memory removes its revision history and provenance.

### characters-continuity-modes

**Question** How does Chat Buddy Characters handle history differently in Ongoing, Storyline, and Timeline?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9375
- Latency (ms) · total 2199.86 · retrieval 339.21 · generation 1860.5876349611208
- Tokens · query input 18 · generation input 1215 · generation output 282
- Estimated cost (USD) · total 0.00218061 · query 0.00000036 · generation 0.00218025

> Ongoing is one continuous, branchable conversation that relies on a rolling summary and does not use extracted long-term memory. &#91;1&#93;
>
> Storyline treats history as a named sequence of scenes: users can retry, choose alternatives, or branch within the latest scene, but branching from an older scene after later history exists requires a reviewed, independent fork. &#91;1&#93;
>
> Timeline organizes history by day. A day is created only when interaction begins, using the captured local timezone; only the latest open day can be retried or branched, while closed days remain readable but cannot be changed or forked. &#91;1&#93;
>
> Timeline uses only the current day's transcript as short-term history, while eligible memory and evolution can carry across days. &#91;1&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — Ongoing is continuous and branchable, keeps a rolling summary, and has no extracted long-term memory.
2. **covered** — Storyline organizes a continuity into scenes. Branching from an older scene with later history requires a reviewed independent fork.
3. **covered** — Timeline creates days using the captured timezone as interaction begins. Closed days are readable, with retry and branching confined to the latest open day.
4. **covered** — Only the current day's transcript supplies Timeline short-term history. Eligible memory and evolution carry across days.

### characters-evolution-acceptance

**Question** How does an accepted relationship change in Characters go from a completed selected turn to durable state?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3172.51 · retrieval 320.44 · generation 2852.017008000985
- Tokens · query input 18 · generation input 1304 · generation output 423
- Estimated cost (USD) · total 0.00288186 · query 0.00000036 · generation 0.0028815

> After the visible reply is committed, &#96;EvolutionEffectService.process&#96; checks that the persona reply directly follows its user message on the continuity’s selected path, reserves one idempotent effect for the persona checkpoint, and selects a bounded snapshot. &#96;BaselineEvolutionStrategy.propose&#96; turns the structured output into typed commands, with each command citing the new turn. &#91;2&#93;
>
> The proposal is then validated atomically for provenance, scope, evidence, bounds, duplicate targets, expected current values, intent, boundaries, legal transitions, thresholds, and persona-core compatibility. If it is accepted, &#96;DbEvolutionRepository.complete&#96; commits the terminal effect and writes one immutable event per command plus both projection caches in a single transaction. &#91;2&#93;
>
> The durable relationship state is then rebuilt by replaying accepted events in deterministic order from the reviewed relationship and no adaptations. Only selected cited exchanges remain eligible, later evidence is excluded for as-of replay, and the projections are rebuildable caches rather than the source of truth. &#91;2&#93; &#91;3&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — The service verifies the completed turn on the selected path and reserves an idempotent effect for the persona checkpoint.
2. **covered** — The strategy receives a bounded snapshot and proposes typed changes, each citing the new turn.
3. **not covered** — Application validation checks evidence and policy and rejects a failed proposal as a whole. A valid empty proposal records no change.
4. **covered** — Acceptance commits the terminal effect, an immutable event per command, and both projection caches in one transaction.

### characters-evolution-replay-and-correction

**Question** What happens to a Characters persona adaptation when I switch branches, and how can I inspect or correct it?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9444444444444444
- Latency (ms) · total 2781.47 · retrieval 325.77 · generation 2455.637885024771
- Tokens · query input 21 · generation input 1352 · generation output 284
- Estimated cost (USD) · total 0.00229242 · query 0.00000042 · generation 0.002292

> When you switch branches to a saved alternative, a persona adaptation can become inactive because the replay only keeps events whose cited exchanges remain selected; switching back can restore its eligibility. A reviewed Storyline fork copies only evolution supported by copied history, while a fresh continuity inherits none. &#91;3&#93;
>
> To inspect it, open the continuity page and expand Relationship evolution to compare the starting and current state, inspect milestones and active adaptations, and read the exact user/persona exchanges behind the inference. The inspection service also distinguishes selected evidence from the active interpretation and shows rejected effects for diagnostics. &#91;1&#93;
>
> To correct it, on an active continuity you can exclude, replace, or restore an interpretation. That appends a correction and rebuilds future context without editing the original event, transcript, or authored persona. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Replay starts from the reviewed starting relationship and no adaptations, using accepted events whose exact cited exchanges remain selected.
2. **covered** — Switching branches can deactivate an event and reselecting its evidence can restore eligibility.
3. **covered** — The Relationship evolution panel exposes active adaptations and the supporting user and persona exchanges.
4. **covered** — On an active continuity, excluding, replacing, or restoring an interpretation appends a correction and leaves the original event and transcript intact.

### boardlight-refund-window

**Question** How many days after a Boardlight Pro payment can a customer request a refund?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1397.19 · retrieval 308.45 · generation 1088.7203480815515
- Tokens · query input 16 · generation input 1051 · generation output 61
- Estimated cost (USD) · total 0.00106307 · query 0.00000032 · generation 0.00106275

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### characters-standalone-release-date

**Question** On what date will Chat Buddy Characters launch as a standalone application?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1663.88 · retrieval 371.97 · generation 1291.8899749638513
- Tokens · query input 13 · generation input 1090 · generation output 44
- Estimated cost (USD) · total 0.00101576 · query 0.00000026 · generation 0.0010155

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.
