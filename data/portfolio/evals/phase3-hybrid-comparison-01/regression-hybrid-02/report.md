# Evaluation report

Index `a7dca16f6c66f2250d30c9a37dcd5e5c6f5df3beff6cbaa9b0fd07470b4b87b0` · 27 cases · 0 execution errors · Retrieval `hybrid` (top 5)

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 0.9855072463768116 | 23 |
| Citation validity | 1.0 | 23 |
| Outcome accuracy | 1.0 | 27 |
| Faithfulness | 0.9510479096291453 | 23 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.05506670 (27/27 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "3c14f8b84b03554af923cd546c506f5ee4206d62945677375ee02fa06f0ee3ba",
  "dataset_sha256": "5adf997d1e9c2fdb289d1c0704a8e83bb7f2316cd987382ba2209271dd2de2ff",
  "cases_sha256": "5751882512d7f0f89a8b3fb517c761eb120dcf8d5a308f5499b11064c07f172a",
  "cases": {}
}
```

## Cases

### chat-context-budget

**Question** When a general Chat conversation approaches the selected model's context limit, what stays in the prompt and what can be dropped?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3756.32 · retrieval 1591.69 · generation 2164.5651949802414
- Tokens · query input 24 · generation input 1064 · generation output 242
- Estimated cost (USD) · total 0.00188748 · query 0.00000048 · generation 0.001887

> When a general Chat conversation nears the model’s context limit, the current input, the active conversation summary, and the configured minimum of recent uncovered complete turns stay in the prompt whenever they are present. Chat then tries active memories first, in most-recently-updated order, and then additional uncovered turns newest first. &#91;1&#93;
>
> Anything optional that does not fit can be dropped whole. In particular, older uncovered turns may be left out, and when the eligible context exceeds the trigger, Chat can compress the oldest uncovered complete turns into the prior summary while leaving recent turns verbatim. &#91;1&#93; &#91;2&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Prompt capacity reserves space for the requested or default output and fixed prompt overhead.
2. **not covered** — The current input appears once. An active summary and the configured minimum of recent uncovered complete turns are mandatory when present.
3. **covered** — Active memories are tried by most recent update, followed by extra uncovered turns newest first. Optional items that do not fit are skipped whole.
4. **not covered** — Incomplete output is excluded and the response provider is not called if mandatory context still cannot fit.

### chat-summary-and-memory

**Question** What is the difference between a rolling summary and an extracted memory in general Chat, and can either reach Characters?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3474.81 · retrieval 322.15 · generation 3152.5983340106905
- Tokens · query input 22 · generation input 1191 · generation output 473
- Estimated cost (USD) · total 0.00302219 · query 0.00000044 · generation 0.00302175

> In general Chat, a rolling summary is a compressed account of a conversation’s completed history: it compresses the oldest uncovered complete turns, keeps recent turns verbatim, and is not a verbatim transcript or a shared memory. &#91;3&#93;
>
> An extracted memory is created from the exact committed user/assistant pair, not from summaries or partial turns. It has a stable ID, revision history, and provenance, and current active revisions are the ones eligible for use across Chat conversations, subject to prompt budget. &#91;1&#93;
>
> Neither Chat rolling summaries nor Chat extracted memories reach Characters. Characters never receives Chat memories or summaries, because the areas are separated and do not share cross-area imports or queries. &#91;1&#93;
>
> Characters has its own continuity modes: Ongoing uses a rolling summary and no extracted long-term memory, while Storyline and Timeline have branch- and time-aware extracted memory. &#91;2&#93;

Required facts: 2/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The rolling summary compresses older completed turns within one conversation and records the newest assistant message covered.
2. **covered** — Extraction uses the exact committed user and assistant turn. Current active memory revisions are eligible across Chat conversations as the prompt budget allows.
3. **covered** — Characters receives neither general Chat summaries nor general Chat memories.

### chat-memory-lifecycle

**Question** What happens to extracted Chat memories when their source conversation is deleted, and how can a user remove a memory?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8
- Latency (ms) · total 1986.56 · retrieval 347.63 · generation 1638.8781010173261
- Tokens · query input 22 · generation input 1229 · generation output 197
- Estimated cost (USD) · total 0.00180869 · query 0.00000044 · generation 0.00180825

> If the source conversation is deleted, extracted memories are not deleted; they remain intact, and their source is marked unavailable. &#91;1&#93;
>
> A user can remove a memory by excluding it reversibly, or by permanently purging its revision history and provenance. &#91;1&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — Deleting the conversation removes its summaries and leaves its extracted memories with their source marked unavailable.
2. **not covered** — A user can reversibly exclude or reactivate a memory.
3. **covered** — Permanently purging a memory removes its revision history and provenance.

### characters-continuity-modes

**Question** How does Chat Buddy Characters handle history differently in Ongoing, Storyline, and Timeline?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1993.12 · retrieval 463.24 · generation 1529.8123189713806
- Tokens · query input 18 · generation input 1029 · generation output 242
- Estimated cost (USD) · total 0.00186111 · query 0.00000036 · generation 0.00186075

> Ongoing treats history as one continuous, branchable conversation with a rolling summary, and it does not use extracted long-term memory. &#91;1&#93;
>
> Storyline treats history as a named sequence of scenes: users can retry, pick alternatives, or branch within the latest scene, but if they branch from an older scene after later history exists, they must create a reviewed independent fork. &#91;1&#93;
>
> Timeline treats history as day-based: a day is created only when interaction begins, only the latest open day can be retried or branched, closed days are readable but immutable, and it uses only the current day's transcript as short-term history while carrying branch- and time-aware extracted memory across days. &#91;1&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **covered** — Ongoing is continuous and branchable, keeps a rolling summary, and has no extracted long-term memory.
2. **covered** — Storyline organizes a continuity into scenes. Branching from an older scene with later history requires a reviewed independent fork.
3. **not covered** — Timeline creates days using the captured timezone as interaction begins. Closed days are readable, with retry and branching confined to the latest open day.
4. **not covered** — Only the current day's transcript supplies Timeline short-term history. Eligible memory and evolution carry across days.

### characters-evolution-acceptance

**Question** How does an accepted relationship change in Characters go from a completed selected turn to durable state?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8947368421052632
- Latency (ms) · total 3321.58 · retrieval 574.76 · generation 2746.762955095619
- Tokens · query input 18 · generation input 1304 · generation output 403
- Estimated cost (USD) · total 0.00279186 · query 0.00000036 · generation 0.0027915

> An accepted relationship change starts when the visible reply is committed on the continuity’s selected path, and the evolution service confirms that this persona reply directly follows its user message. Archived continuities cannot evolve, and the service reserves one idempotent effect per persona checkpoint while taking a bounded snapshot. &#91;1&#93;
>
> The proposal is then validated atomically for provenance, scope, source, revisions, and evidence eligibility, along with bounds, duplicate targets, expected current values, intent, boundaries, legal transitions, thresholds, and persona-core compatibility. If validation succeeds, the acceptance is recorded as a terminal effect. &#91;1&#93;
>
> Persistence happens in one transaction: the repository completes the terminal effect and, on acceptance, writes one immutable event per command plus both projection caches. Each event stores the typed change, rationale, exact evidence references, revisions, timestamp, and configuration provenance; rejection or no change leaves the projections untouched. &#91;1&#93;
>
> After that, projection replay rebuilds the durable state from the reviewed relationship by replaying accepted events in deterministic order. The system starts from the reviewed relationship and no adaptations, and the projections are rebuildable caches rather than the source of truth. &#91;1&#93;
>
> In Characters, the resulting durable state is what the continuity page shows under Relationship evolution, where users can compare the starting and current state, inspect milestones and active adaptations, and read the exact exchanges behind the inference. &#91;2&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **covered** — The service verifies the completed turn on the selected path and reserves an idempotent effect for the persona checkpoint.
2. **not covered** — The strategy receives a bounded snapshot and proposes typed changes, each citing the new turn.
3. **not covered** — Application validation checks evidence and policy and rejects a failed proposal as a whole. A valid empty proposal records no change.
4. **covered** — Acceptance commits the terminal effect, an immutable event per command, and both projection caches in one transaction.

### characters-evolution-replay-and-correction

**Question** What happens to a Characters persona adaptation when I switch branches, and how can I inspect or correct it?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9166666666666666
- Latency (ms) · total 2524.10 · retrieval 352.49 · generation 2171.5571709210053
- Tokens · query input 21 · generation input 1363 · generation output 281
- Estimated cost (USD) · total 0.00228717 · query 0.00000042 · generation 0.00228675

> When you switch to a saved alternative branch, a persona adaptation can become inactive because the replay only includes cited exchanges that remain selected; switching back can restore its eligibility. The projections are rebuilt from the reviewed relationship and accepted events, so the branch you are on determines whether that adaptation is applied. &#91;3&#93;
>
> To inspect it, open the continuity page and expand Relationship evolution to compare the starting and current state, inspect milestones and active adaptations, and read the exact user/persona exchanges behind the inference. To correct it on an active continuity, you can exclude, replace, or restore the interpretation; this appends a correction and rebuilds future context without editing the original event, transcript, or authored persona. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Replay starts from the reviewed starting relationship and no adaptations, using accepted events whose exact cited exchanges remain selected.
2. **covered** — Switching branches can deactivate an event and reselecting its evidence can restore eligibility.
3. **covered** — The Relationship evolution panel exposes active adaptations and the supporting user and persona exchanges.
4. **covered** — On an active continuity, excluding, replacing, or restoring an interpretation appends a correction and leaves the original event and transcript intact.

### diabetes-data-cleaning-and-splits

**Question** How did Diabetes Prediction clean the dataset, and which split was used for exploration, choosing thresholds, and reporting the final results?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2371.96 · retrieval 453.18 · generation 1918.718705070205
- Tokens · query input 25 · generation input 1458 · generation output 213
- Estimated cost (USD) · total 0.0020525 · query 0.0000005 · generation 0.002052

> The dataset was cleaned by removing 3,854 duplicate rows and then 182 rows with conflicting labels, reducing 100,000 rows to 95,964 before splitting. The exact rule for identifying label conflicts was not specified in the supplied materials. &#91;2&#93; &#91;1&#93;
>
> Exploration was limited to the training split, the validation split was used to compare and choose decision thresholds, and the held-out test split was used to report the final results. &#91;2&#93; &#91;4&#93; &#91;1&#93;

Required facts: 4/5 judged facts covered · 5/5 reviewed.

1. **not covered** — Removing duplicates reduced 100,000 rows to 96,146.
2. **covered** — Removing conflicting labels left 95,964 rows.
3. **covered** — Exploration was limited to the training split.
4. **covered** — Operating thresholds were selected on the validation split.
5. **covered** — The final results came from the held-out test split.

### diabetes-operating-points

**Question** For HistGradientBoosting, which cutoffs did Diabetes Prediction select for triage and balanced mode, what criteria did each policy have to meet, and how did each do on the held-out test split?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2379.95 · retrieval 311.02 · generation 2068.8871109159663
- Tokens · query input 41 · generation input 1647 · generation output 260
- Estimated cost (USD) · total 0.00240607 · query 0.00000082 · generation 0.00240525

> For the HistGradientBoosting model, Diabetes Prediction selected a cutoff of 0.3631 for triage and 0.8871 for balanced mode. Triage had to meet recall at least 0.96 and precision at least 0.25, while balanced mode had to meet F1 at least 0.68. On the held-out test split, triage achieved recall 0.9607, precision 0.4024, and F1 0.5672; balanced achieved recall 0.6663, precision 0.9756, and F1 0.7918. &#91;3&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — The triage policy required recall of at least 0.96 and precision of at least 0.25.
2. **covered** — The triage cutoff was 0.3631, with held-out recall 0.9607 and precision 0.4024.
3. **covered** — The balanced policy required F1 of at least 0.68.
4. **covered** — The balanced cutoff was 0.8871, with held-out F1 of 0.7918.

### diabetes-mode-switch-and-shap

**Question** In the local Diabetes Prediction app, what happens to the model, predicted probability, label, and SHAP explanation when I switch operating modes for the same input?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2378.53 · retrieval 333.51 · generation 2044.9798119952902
- Tokens · query input 32 · generation input 1392 · generation output 163
- Estimated cost (USD) · total 0.00177814 · query 0.00000064 · generation 0.0017775

> In the local app, switching operating modes does not change the model: it uses the same frozen HistGradientBoosting model artifact. For the same input, the predicted probability stays the same, and the SHAP explanation stays the same as well. What can change is the predicted label, because the mode only changes the probability threshold applied after scoring. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — Both modes use the same frozen HistGradientBoosting artifact.
2. **covered** — The selected mode changes the threshold, which can change the binary label for the same input.
3. **covered** — The predicted probability stays the same.
4. **not covered** — The SHAP explanation stays the same because it explains the probability in the transformed feature space.

### diabetes-sagemaker-threshold-artifact

**Question** How does thresholds.json get from SageMaker training into evaluation and inference, and do the two scripts agree when the positive-class probability exactly equals the cutoff?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2907.16 · retrieval 353.06 · generation 2553.9211339782923
- Tokens · query input 30 · generation input 1600 · generation output 359
- Estimated cost (USD) · total 0.0028161 · query 0.0000006 · generation 0.0028155

> In training, the SageMaker scikit-learn job writes &#96;thresholds.json&#96; into the model directory alongside &#96;model.joblib&#96; and &#96;metadata.json&#96;. The evaluation step is a SageMaker Processing job that reads a model archive from &#96;models/model.tar.gz&#96; and loads the pipeline, metadata, and thresholds from that archive. The inference endpoint is configured to use the same archive path and loads &#96;model.joblib&#96; and &#96;thresholds.json&#96; together. The supplied code does not show the artifact being copied from the training job to that fixed S3 path, only that the evaluation and deployment configurations expect it there. &#91;1&#93;
>
> The two scripts do not agree at the exact cutoff. Inference predicts positive when the positive-class probability is greater than or equal to the threshold, while evaluation treats the cutoff as strictly greater than the threshold. So if the probability exactly equals the cutoff, inference returns positive and evaluation does not. &#91;1&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — sm&#95;train.py writes the fixed triage and balanced thresholds to thresholds.json alongside the model artifacts.
2. **covered** — sm&#95;evaluate.py reads the thresholds from the model archive.
3. **not covered** — sm&#95;inference.py loads thresholds.json with the model and chooses the cutoff using the first row's mode for the batch.
4. **covered** — Inference treats equality as positive using &#62;=, while evaluation uses &#62;.

### celebrity-scratch-cnn-and-optimizer

**Question** How did the first Celebrity Faces scratch CNN behave, and what did the comparison of Adam, RMSprop, and momentum SGD show?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9333333333333333
- Latency (ms) · total 2181.53 · retrieval 362.80 · generation 1818.652575952001
- Tokens · query input 26 · generation input 1138 · generation output 228
- Estimated cost (USD) · total 0.00188002 · query 0.00000052 · generation 0.0018795

> The first Celebrity Faces scratch CNN, a two-block model with 32 and 64 filters followed by global average pooling and a 64-unit dense head, learned in the sense that both training and validation loss decreased, but it converged slowly and its validation accuracy fluctuated, so its generalization was unstable and performance was still below deployment needs. &#91;1&#93;
>
> In the optimizer comparison on the deeper 32→64→128 CNN, Adam learned fastest, converged most smoothly, and achieved the highest validation accuracy. RMSprop behaved similarly but with noisier validation results, while momentum SGD learned much more slowly, needed more epochs, and produced lower validation performance. &#91;1&#93;

Required facts: 4/5 judged facts covered · 5/5 reviewed.

1. **covered** — The initial network used 32- and 64-filter convolutional blocks with global average pooling and a dense head.
2. **covered** — Its losses decreased, but training converged slowly and validation accuracy fluctuated.
3. **covered** — Adam learned fastest, converged most smoothly, and gave the highest validation accuracy in the reported comparison.
4. **covered** — RMSprop had noisier validation behavior, while momentum SGD learned more slowly and had lower validation performance.
5. **not covered** — The optimizer change did not overcome the difficulty of learning robust features from this dataset.

### celebrity-regularization-tradeoffs

**Question** In Celebrity Faces Experiment 3, what did dropout and stronger augmentation change on their own, and what happened when they were combined?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2377.82 · retrieval 452.27 · generation 1925.4896719940007
- Tokens · query input 26 · generation input 1111 · generation output 174
- Estimated cost (USD) · total 0.00161677 · query 0.00000052 · generation 0.00161625

> In Experiment 3, dropout alone reduced overfitting and narrowed the training–validation gap, while stronger augmentation alone made training harder, delayed overfitting, and improved robustness. &#91;1&#93;
>
> When dropout and stronger augmentation were combined, they gave the best reported balance between learning and generalization, although the model still struggled to learn useful visual features from the dataset. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — Dropout alone reduced overfitting and narrowed the training–validation gap.
2. **covered** — Stronger augmentation alone made training harder, delayed overfitting, and improved robustness.
3. **covered** — The combination gave the best reported balance between learning and generalization, while feature learning remained limited.

### celebrity-framework-and-transfer-learning

**Question** What did the PyTorch Lightning port show about framework choice, and what experiment did Celebrity Faces propose next?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2318.77 · retrieval 669.10 · generation 1649.6021860511974
- Tokens · query input 22 · generation input 1260 · generation output 174
- Estimated cost (USD) · total 0.00172844 · query 0.00000044 · generation 0.001728

> The PyTorch Lightning port showed that the TensorFlow and PyTorch runs had similar learning curves and reached comparable performance, suggesting that framework choice was not the bottleneck. &#91;1&#93;
>
> Celebrity Faces proposed next testing transfer learning by using an ImageNet-pretrained backbone as a feature extractor and training a 10-class classifier on top, then comparing validation performance with the scratch baseline. &#91;3&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Experiment 4 ported the best TensorFlow scratch configuration to PyTorch with PyTorch Lightning, retaining dropout and stronger augmentation.
2. **covered** — The two implementations had similar learning curves and comparable performance.
3. **not covered** — The reported pattern pointed to limited feature learning with the small dataset rather than framework choice.
4. **covered** — The proposed next experiment uses ImageNet-pretrained features for 10-class classification and compares validation performance with the scratch baseline.

### support-desk-boardlight-account-scope

**Question** Can a Support Desk operator use the implemented Boardlight workflow to verify that a customer's Pro subscription is active?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.6666666666666666
- Latency (ms) · total 2039.18 · retrieval 702.55 · generation 1336.5851429989561
- Tokens · query input 22 · generation input 1345 · generation output 156
- Estimated cost (USD) · total 0.00171119 · query 0.00000044 · generation 0.00171075

> No. The implemented Boardlight workflow cannot verify a customer's Pro subscription status; verifying payment, subscription, or membership status is still planned, not implemented. &#91;2&#93;
>
> The current flow can explain general account checks, but it does not support account investigation or subscription verification for a specific customer. &#91;2&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The current operator workflow answers general Boardlight product questions with an unreviewed draft and versioned evidence, or an evidence gap.
2. **covered** — It cannot verify an individual customer's subscription, payment, or membership status.
3. **not covered** — Authorized account investigation and case workflows are planned.

### support-desk-lookup-and-abstention

**Question** What limits apply to lookup&#95;references, what can its citation checks establish, and what does a Boardlight operator get when the references are insufficient?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2564.51 · retrieval 355.54 · generation 2208.9016790268943
- Tokens · query input 28 · generation input 1478 · generation output 315
- Estimated cost (USD) · total 0.00252656 · query 0.00000056 · generation 0.002526

> &#96;lookup&#95;references&#96; allows up to two lookups per generation, with up to four sources per lookup. &#91;2&#93;
>
> Its citation checks can verify citation references and exact citation sets against the sent context or authored expectations, but they do not establish that a source actually supports a claim. &#91;1&#93; &#91;3&#93;
>
> When the references are insufficient, the operator gets an unreviewed draft with an explicit evidence gap that explains the gap, gives a concrete next step, and returns an empty evidence list. &#91;2&#93; &#91;4&#93; &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — lookup&#95;references supplies packaged, versioned Boardlight v1 documentation.
2. **covered** — Each generation allows up to two lookups with up to four sources per lookup.
3. **covered** — The application checks citation references, and a passing check alone does not establish claim support.
4. **covered** — The current evidence-gap response explains the gap, gives a concrete next step, and returns an empty evidence list.

### support-desk-idempotency-and-linked-retry

**Question** When resending a Boardlight question, how does Support Desk distinguish reopening a saved draft, resubmitting the same UUID, and explicitly retrying a failed attempt?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2147.04 · retrieval 341.96 · generation 1804.9299099948257
- Tokens · query input 34 · generation input 1325 · generation output 250
- Estimated cost (USD) · total 0.00211943 · query 0.00000068 · generation 0.00211875

> Reopening a saved draft is an owner-scoped action in Saved drafts: the authenticated operator can page through and reopen only their own saved questions, drafts, and evidence, and that reopen happens without another model call. &#91;1&#93; &#91;3&#93;
>
> Resubmitting the same UUID means reusing the client submission UUID as the idempotency key. An exact repeat of the authenticated submission replays the stored terminal outcome without calling the model again, while reuse with different input is rejected. &#91;2&#93;
>
> An explicit retry is different from resubmitting the same UUID: it uses a new submission UUID, points to a failed, timed-out, or cancelled attempt, stays under the original interaction, and each attempt can have only one direct retry. &#91;2&#93;

Required facts: 5/5 judged facts covered · 5/5 reviewed.

1. **covered** — An operator can reopen only their own saved drafts without another model call.
2. **covered** — An exact repeat of an authenticated submission UUID replays the stored terminal outcome without another model call.
3. **covered** — Reusing the UUID with different input is rejected.
4. **covered** — An explicit retry uses a new UUID, names the prior failed attempt, and stays under the original interaction.
5. **covered** — Each attempt can have only one direct retry.

### support-desk-boardlight-judge-disagreements

**Question** What did the Boardlight evaluation find that passing structural checks and a perfect Faithfulness score could still miss?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2283.67 · retrieval 309.61 · generation 1974.011454032734
- Tokens · query input 21 · generation input 1409 · generation output 259
- Estimated cost (USD) · total 0.00222267 · query 0.00000042 · generation 0.00222225

> The evaluation found that even when a case passed all structural checks and scored a perfect 1.00 on Faithfulness, it could still miss instruction-handling problems, such as failing to clarify which set of link instructions applied before answering. &#91;1&#93;
>
> It also showed that a perfect Faithfulness score could still miss an unsupported implication in the answer, like claiming that freeing one slot could let a Free workspace have six members when human review rejected that inference. &#91;1&#93;

Required facts: 0/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The Q11 fixture passed the structural checks while claiming 90 boards from BL-PLANS, which says the limit is three.
2. **not covered** — The Q10 draft gave both sets of link instructions instead of first clarifying which applied, despite scoring 1.00 in both paid runs.
3. **not covered** — In the repeat run, human review rejected Q01's implication that a Free workspace could have six members despite a 1.00 Faithfulness score.

### lab-current-answer-path-and-agentic-plan

**Question** What does Portfolio Retrieval Lab currently do when a reviewer submits a question, and where do multi-turn chat and agentic retrieval fit in its roadmap?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2980.69 · retrieval 306.65 · generation 2673.9639319712296
- Tokens · query input 30 · generation input 1386 · generation output 358
- Estimated cost (USD) · total 0.0026511 · query 0.0000006 · generation 0.0026505

> When a reviewer submits a question, Portfolio Retrieval Lab sends it from Streamlit to FastAPI, resolves the active reviewed index in PostgreSQL with pgvector, ranks excerpts by exact cosine similarity with deterministic source-ID and start-line tie-breaking, and sends up to five excerpts to generation; the assistant then returns a cited answer or abstains if the evidence is insufficient. &#91;2&#93;
>
> In the roadmap, deterministic multi-turn chat comes first in Phase 4, and agentic retrieval is introduced there as a comparison point via one read-only retrieval agent that can decompose questions or retry within strict limits. Phase 5 then uses measured quality, latency, cost, and reliability to route requests to the least complex adequate path. None of enhanced retrieval, multi-turn chat, agentic retrieval, or routing is implemented through Slice 2. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Streamlit sends the question to FastAPI through a typed client.
2. **covered** — FastAPI searches the active PostgreSQL/pgvector build using exact cosine ranking and sends up to five excerpts to generation.
3. **covered** — The current assistant is single-turn and returns a cited answer or abstains when evidence is insufficient.
4. **covered** — Phase 4 plans deterministic multi-turn chat before comparing it with a bounded read-only retrieval agent.

### lab-index-activation-and-rollback

**Question** In Portfolio Retrieval Lab, what identifies an index build, and how can someone check, activate, or roll back a build without losing the previous one?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8571428571428571
- Latency (ms) · total 2204.27 · retrieval 340.25 · generation 1863.9525120379403
- Tokens · query input 31 · generation input 1213 · generation output 209
- Estimated cost (USD) · total 0.00185087 · query 0.00000062 · generation 0.00185025

> An index build is identified by a build ID that hashes the corpus version, chunking revision, embedding model, and embedding dimensions. &#91;1&#93;
>
> Someone can check or benchmark a candidate build by its ID against the pinned evaluation cases before explicitly activating it. &#91;1&#93;
>
> If a build fails, the active pointer stays unchanged, so the previous build is preserved; rolling back means reactivating that prior build. &#91;1&#93;

Required facts: 3/5 judged facts covered · 5/5 reviewed.

1. **covered** — The build ID hashes the corpus version, chunking revision, embedding model, and embedding dimensions.
2. **not covered** — An existing build ID skips re-embedding.
3. **not covered** — A new build publishes metadata and chunks atomically, and a failed build leaves the active pointer unchanged.
4. **covered** — A candidate can be queried or benchmarked by ID before explicit activation.
5. **covered** — Rollback reactivates a prior build.

### lab-evaluation-retrieval-versus-generation

**Question** When the Lab's Phase 3 vector rerun covered more required facts than Phase 2, what changed, and how does the benchmark distinguish a retrieval miss from an answer omission?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9166666666666666
- Latency (ms) · total 3765.29 · retrieval 348.32 · generation 3416.9100240105763
- Tokens · query input 36 · generation input 1449 · generation output 505
- Estimated cost (USD) · total 0.00335997 · query 0.00000072 · generation 0.00335925

> The Phase 3 vector rerun covered more required facts even though retrieval did not change: it had the same ranked evidence ranges and sent excerpts as Phase 2, and the reported improvement from 29/42 to 34/42 happened despite identical retrieved evidence. That indicates the change was in answer generation quality, not in retrieval. &#91;1&#93; &#91;2&#93; &#91;4&#93;
>
> The benchmark separates a retrieval miss from an answer omission by scoring these stages differently. Recall@5 and sent-evidence coverage check whether the retrieved or actually sent excerpts contain the expected evidence ranges, while required-fact review checks whether the saved answer itself includes each numbered fact. So a retrieval miss is when the needed evidence is not present in the retrieved/sent excerpts, whereas an answer omission is when the evidence is present in the sent excerpts but the answer still leaves the fact out. &#91;1&#93; &#91;2&#93; &#91;3&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **covered** — Required-fact coverage rose from 29/42 to 34/42 with the same ranked evidence and sent excerpts.
2. **not covered** — Recall@5 measures coverage in the first five hits, while sent-evidence coverage measures the excerpts actually sent to generation.
3. **not covered** — The eight facts still missing or partial all had support in the sent excerpts, so they were generation omissions.

### compare-google-sign-in-and-group-authorization

**Question** After Google/Cognito sign-in, which component owns browser authentication in Support Desk and Portfolio Retrieval Lab, what credentials reach FastAPI, and which group does each API require?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8888888888888888
- Latency (ms) · total 3119.87 · retrieval 289.84 · generation 2829.966868972406
- Tokens · query input 35 · generation input 1330 · generation output 439
- Estimated cost (USD) · total 0.0029737 · query 0.0000007 · generation 0.002973

> In Support Desk, Streamlit owns the browser authentication flow and application session after Google/Cognito sign-in. In Portfolio Retrieval Lab, the ALB owns browser sign-in and session refresh before normal UI traffic is forwarded. &#91;2&#93; &#91;1&#93;
>
> What reaches FastAPI differs by app: Support Desk forwards only the Cognito access token, while Portfolio Retrieval Lab forwards the ALB assertion header and the Cognito access token. &#91;2&#93; &#91;1&#93;
>
> FastAPI in Support Desk requires membership in the operators group, while FastAPI in Portfolio Retrieval Lab requires the reviewers group. &#91;2&#93; &#91;1&#93;

Required facts: 4/5 judged facts covered · 5/5 reviewed.

1. **covered** — Support Desk's Streamlit UI owns the OIDC browser sign-in and application session.
2. **covered** — Support Desk forwards only the Cognito access token and requires the operators group.
3. **covered** — Portfolio Retrieval Lab's ALB manages browser sign-in.
4. **covered** — The Lab forwards both the ALB-signed identity assertion and the Cognito access token for verification.
5. **not covered** — The Lab requires matching subjects and membership in the reviewers group.

### compare-phoenix-failure-traces

**Question** What did the local Phoenix smoke checks show when a reference lookup failed in Support Desk versus when generation timed out in Portfolio Retrieval Lab?

- Expected answered. Observed answered.
- Recall 0.6666666666666666 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1748.61 · retrieval 347.84 · generation 1400.6939779501408
- Tokens · query input 27 · generation input 1307 · generation output 138
- Estimated cost (USD) · total 0.00160179 · query 0.00000054 · generation 0.00160125

> In Support Desk, the local Phoenix smoke check for a failed reference lookup showed the tool span recording lookup&#95;failed, and the request returned HTTP 502. &#91;1&#93;
>
> In Portfolio Retrieval Lab, the local smoke check for generation timing out showed a forced generation timeout returning HTTP 504, with the request also producing a five-span trace. &#91;2&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Support Desk links the POST /questions request, agent run, and reference lookup tool spans.
2. **covered** — The rejected lookup recorded lookup&#95;failed on the tool span and returned HTTP 502.
3. **not covered** — The Lab links UI and API activity across retrieval and generation, with a trace ID in the API request&#95;completed log.
4. **not covered** — The Lab's forced generation timeout returned HTTP 504, appeared in a five-span trace, and incremented the provider timeout metric.

### compare-dvc-and-mlflow-use

**Question** Both Diabetes Prediction and Celebrity Faces use DVC and MLflow. What data does each project version, and what does each record or publish through MLflow?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1673.29 · retrieval 375.04 · generation 1298.1882080202922
- Tokens · query input 31 · generation input 1089 · generation output 169
- Estimated cost (USD) · total 0.00157787 · query 0.00000062 · generation 0.00157725

> In Diabetes Prediction, DVC versions the prepared dataset splits: the prepared data is a content-addressed three-file directory, and MLflow logs all three dataset splits plus experiment parameters, metrics, and artifacts; the final model is registered in the MLflow Model Registry. &#91;1&#93; &#91;2&#93;
>
> In Celebrity Faces, DVC versions the prepared image data, including the 800-image training split, and MLflow tracks training runs; the TensorFlow baseline uses autologging and saves its learning-curve plot as a run artifact. &#91;3&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — Diabetes Prediction versions its prepared dataset splits with DVC.
2. **covered** — Diabetes Prediction tracks experiments and registers the final model in MLflow.
3. **covered** — Celebrity Faces versions its prepared image data with DVC, including the 800-image training split.
4. **covered** — Celebrity Faces uses MLflow to track training runs. Its TensorFlow baseline uses autologging and saves the learning-curve plot as a run artifact.

### boardlight-refund-window

**Question** How many days after a Boardlight Pro payment can a customer request a refund?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1475.47 · retrieval 342.21 · generation 1133.238582056947
- Tokens · query input 16 · generation input 1229 · generation output 63
- Estimated cost (USD) · total 0.00120557 · query 0.00000032 · generation 0.00120525

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### characters-standalone-release-date

**Question** On what date will Chat Buddy Characters launch as a standalone application?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1426.36 · retrieval 308.73 · generation 1117.6156289875507
- Tokens · query input 13 · generation input 1073 · generation output 44
- Estimated cost (USD) · total 0.00100301 · query 0.00000026 · generation 0.00100275

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### celebrity-pretrained-held-out-accuracy

**Question** What held-out test accuracy did the ImageNet-pretrained classifier achieve in Celebrity Faces?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1565.52 · retrieval 438.14 · generation 1127.3562599672005
- Tokens · query input 17 · generation input 871 · generation output 64
- Estimated cost (USD) · total 0.00094159 · query 0.00000034 · generation 0.00094125

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### diabetes-live-sagemaker-endpoint-url

**Question** What is the current public HTTPS URL of the deployed Diabetes Prediction SageMaker inference endpoint?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1448.01 · retrieval 440.28 · generation 1007.7152949525043
- Tokens · query input 17 · generation input 1504 · generation output 57
- Estimated cost (USD) · total 0.00138484 · query 0.00000034 · generation 0.0013845

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.
