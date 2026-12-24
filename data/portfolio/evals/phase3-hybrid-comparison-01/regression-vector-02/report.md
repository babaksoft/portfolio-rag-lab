# Evaluation report

Index `a7dca16f6c66f2250d30c9a37dcd5e5c6f5df3beff6cbaa9b0fd07470b4b87b0` · 27 cases · 0 execution errors · Retrieval `vector` (top 5)

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 0.9782608695652174 | 23 |
| Citation validity | 1.0 | 22 |
| Outcome accuracy | 0.9629629629629629 | 27 |
| Faithfulness | 0.9805721239544769 | 22 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.05215745 (27/27 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "7b98fa37176872b4fcd557d96d54476f733812a9b6771d91b9ea0a0896c3b41b",
  "dataset_sha256": "5adf997d1e9c2fdb289d1c0704a8e83bb7f2316cd987382ba2209271dd2de2ff",
  "cases_sha256": "77d80b7725c5621492a4468aa47bde134fe45e15cd926f17095f7dad2ebc7e33",
  "cases": {}
}
```

## Cases

### chat-context-budget

**Question** When a general Chat conversation approaches the selected model's context limit, what stays in the prompt and what can be dropped?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9
- Latency (ms) · total 3494.84 · retrieval 1587.95 · generation 1906.8170570535585
- Tokens · query input 24 · generation input 1056 · generation output 207
- Estimated cost (USD) · total 0.00172398 · query 0.00000048 · generation 0.0017235

> As the conversation nears the prompt budget, the current input stays in the prompt exactly once, along with the active conversation summary and the configured minimum number of recent uncovered complete turns when those are mandatory. The system then tries active memories and additional uncovered turns in order, but only as space allows. &#91;1&#93;
>
> Older uncovered complete turns can be compressed into the rolling summary once eligible formatted context exceeds the trigger, and oversized optional items are skipped whole. Recent turns are kept verbatim at first, while older turns are the ones that can be summarized or dropped if they do not fit. &#91;1&#93; &#91;2&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Prompt capacity reserves space for the requested or default output and fixed prompt overhead.
2. **covered** — The current input appears once. An active summary and the configured minimum of recent uncovered complete turns are mandatory when present.
3. **not covered** — Active memories are tried by most recent update, followed by extra uncovered turns newest first. Optional items that do not fit are skipped whole.
4. **not covered** — Incomplete output is excluded and the response provider is not called if mandatory context still cannot fit.

### chat-summary-and-memory

**Question** What is the difference between a rolling summary and an extracted memory in general Chat, and can either reach Characters?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3006.31 · retrieval 388.47 · generation 2617.5732229603454
- Tokens · query input 22 · generation input 1183 · generation output 307
- Estimated cost (USD) · total 0.00226919 · query 0.00000044 · generation 0.00226875

> In general Chat, a rolling summary is a compressed account of one conversation’s completed history: when context gets too large, Chat compresses the oldest uncovered complete turns into the prior summary while keeping recent turns verbatim. It is not a verbatim transcript and not a shared memory. &#91;2&#93;
>
> An extracted memory is different: it is created from the exact committed user/assistant pair, has a stable ID and revision history, and is treated as a logical memory with provenance back to its source turn or correction. &#91;1&#93;
>
> Neither Chat rolling summaries nor Chat extracted memories reach Characters. The excerpts say Characters never receives Chat memories or summaries. &#91;1&#93;
>
> The Characters excerpts also describe separate continuity modes with their own memory behavior, including Storyline and Timeline having branch- and time-aware extracted memory, while Ongoing uses a rolling summary and no extracted long-term memory. &#91;3&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The rolling summary compresses older completed turns within one conversation and records the newest assistant message covered.
2. **not covered** — Extraction uses the exact committed user and assistant turn. Current active memory revisions are eligible across Chat conversations as the prompt budget allows.
3. **covered** — Characters receives neither general Chat summaries nor general Chat memories.

### chat-memory-lifecycle

**Question** What happens to extracted Chat memories when their source conversation is deleted, and how can a user remove a memory?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2391.50 · retrieval 446.28 · generation 1945.164407021366
- Tokens · query input 22 · generation input 1177 · generation output 217
- Estimated cost (USD) · total 0.00185969 · query 0.00000044 · generation 0.00185925

> If the source conversation is deleted, extracted memories are not deleted; they remain intact and their source is marked unavailable. Deleting the source conversation only removes its summaries. &#91;1&#93;
>
> A user can remove a memory by excluding it reversibly, or by permanently purging its revision history and provenance. &#91;1&#93;

Required facts: 2/3 judged facts covered · 3/3 reviewed.

1. **covered** — Deleting the conversation removes its summaries and leaves its extracted memories with their source marked unavailable.
2. **not covered** — A user can reversibly exclude or reactivate a memory.
3. **covered** — Permanently purging a memory removes its revision history and provenance.

### characters-continuity-modes

**Question** How does Chat Buddy Characters handle history differently in Ongoing, Storyline, and Timeline?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2383.45 · retrieval 452.13 · generation 1931.2631250359118
- Tokens · query input 18 · generation input 1215 · generation output 247
- Estimated cost (USD) · total 0.00202311 · query 0.00000036 · generation 0.00202275

> Ongoing uses one continuous, branchable conversation with a rolling summary and no extracted long-term memory. &#91;1&#93;
>
> Storyline treats history as a named sequence of scenes: users can retry, choose alternatives, or branch from the latest scene, but branching from an older scene after later history exists requires a reviewed, independent fork. &#91;1&#93;
>
> Timeline creates a day only when interaction begins, uses the current day's transcript as short-term history, and carries eligible memory and evolution across days. &#91;1&#93;
>
> In Timeline, only the latest open day can be retried or branched; closed days remain readable but cannot be changed or forked. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — Ongoing is continuous and branchable, keeps a rolling summary, and has no extracted long-term memory.
2. **covered** — Storyline organizes a continuity into scenes. Branching from an older scene with later history requires a reviewed independent fork.
3. **not covered** — Timeline creates days using the captured timezone as interaction begins. Closed days are readable, with retry and branching confined to the latest open day.
4. **covered** — Only the current day's transcript supplies Timeline short-term history. Eligible memory and evolution carry across days.

### characters-evolution-acceptance

**Question** How does an accepted relationship change in Characters go from a completed selected turn to durable state?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9411764705882353
- Latency (ms) · total 3069.68 · retrieval 319.07 · generation 2750.5570619832724
- Tokens · query input 18 · generation input 1290 · generation output 360
- Estimated cost (USD) · total 0.00258786 · query 0.00000036 · generation 0.0025875

> After the visible reply is committed, the system verifies that the persona reply directly follows its user message on the continuity's selected path, reserves one idempotent effect for that persona checkpoint, and selects a bounded snapshot. The proposal is then validated atomically for provenance, scope, evidence, bounds, duplicate targets, expected current values, intent, boundaries, legal transitions, thresholds, and persona-core compatibility. If accepted, the terminal effect is committed with one immutable event per command, and that event stores the typed change, rationale, exact evidence references, revisions, timestamp, and configuration provenance. &#91;2&#93;
>
> Once accepted, replay rebuilds the durable state by starting from the reviewed relationship and no adaptations, then replaying accepted events in deterministic order. The projections are rebuildable caches rather than the source of truth, and every cited exchange must remain selected; changing the selected evidence can deactivate an event, while switching back can restore its eligibility. &#91;2&#93;
>
> The continuity remains isolated within one identity and persona, and accepted evolution carries across only within that continuity mode. Storyline and Timeline can preserve or propagate evolution through reviewed history, while a fresh continuity inherits none. &#91;3&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **covered** — The service verifies the completed turn on the selected path and reserves an idempotent effect for the persona checkpoint.
2. **not covered** — The strategy receives a bounded snapshot and proposes typed changes, each citing the new turn.
3. **not covered** — Application validation checks evidence and policy and rejects a failed proposal as a whole. A valid empty proposal records no change.
4. **not covered** — Acceptance commits the terminal effect, an immutable event per command, and both projection caches in one transaction.

### characters-evolution-replay-and-correction

**Question** What happens to a Characters persona adaptation when I switch branches, and how can I inspect or correct it?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2944.53 · retrieval 678.86 · generation 2265.6124669592828
- Tokens · query input 21 · generation input 1352 · generation output 340
- Estimated cost (USD) · total 0.00254442 · query 0.00000042 · generation 0.002544

> When you switch branches, the selected evidence for an adaptation can change: every cited exchange must remain selected, so switching to a saved alternative can deactivate an event, and switching back can restore its eligibility. A reviewed Storyline fork copies only evolution supported by the copied history, while a fresh continuity inherits none. &#91;3&#93;
>
> To inspect a character’s persona adaptation, go to the continuity page and expand Relationship evolution. There you can compare the starting and current state, inspect milestones and active adaptations, and read the exact user/persona exchanges behind the inference. The inspection service also distinguishes the selected evidence from the active interpretation and shows rejected effects for diagnostics. &#91;1&#93;
>
> To correct it on an active continuity, users can exclude, replace, or restore an interpretation. This appends a correction and rebuilds future context without editing the original event, transcript, or authored persona. &#91;1&#93;
>
> The excerpts also say adaptations do not rewrite the authored persona or store factual memories. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Replay starts from the reviewed starting relationship and no adaptations, using accepted events whose exact cited exchanges remain selected.
2. **covered** — Switching branches can deactivate an event and reselecting its evidence can restore eligibility.
3. **covered** — The Relationship evolution panel exposes active adaptations and the supporting user and persona exchanges.
4. **covered** — On an active continuity, excluding, replacing, or restoring an interpretation appends a correction and leaves the original event and transcript intact.

### diabetes-data-cleaning-and-splits

**Question** How did Diabetes Prediction clean the dataset, and which split was used for exploration, choosing thresholds, and reporting the final results?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2018.20 · retrieval 439.46 · generation 1578.675658092834
- Tokens · query input 25 · generation input 975 · generation output 191
- Estimated cost (USD) · total 0.00159125 · query 0.0000005 · generation 0.00159075

> The dataset was cleaned by removing 3,854 duplicate rows and then 182 rows with conflicting labels, reducing it from 100,000 to 95,964 rows before splitting. The excerpts do not specify the exact rule used to identify the conflicting labels. &#91;2&#93;
>
> The training split (80%) was used for exploratory analysis and model fitting, the validation split (10%) was used to compare probability thresholds and select operating points, and the held-out test split (10%) was used to report the final results. &#91;2&#93; &#91;5&#93;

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
- Latency (ms) · total 2283.83 · retrieval 398.96 · generation 1884.7645199857652
- Tokens · query input 41 · generation input 1359 · generation output 265
- Estimated cost (USD) · total 0.00221257 · query 0.00000082 · generation 0.00221175

> For HistGradientBoosting, the selected cutoff for triage was 0.3631, and the policy had to meet recall of at least 0.96 and precision of at least 0.25. On the held-out test split at that threshold, triage achieved recall 0.9607, precision 0.4024, and F1 0.5672. &#91;3&#93;
>
> For HistGradientBoosting, the selected cutoff for balanced mode was 0.8871, and the policy had to meet F1 of at least 0.68. On the held-out test split at that threshold, balanced achieved recall 0.6663, precision 0.9756, and F1 0.7918. &#91;3&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — The triage policy required recall of at least 0.96 and precision of at least 0.25.
2. **covered** — The triage cutoff was 0.3631, with held-out recall 0.9607 and precision 0.4024.
3. **covered** — The balanced policy required F1 of at least 0.68.
4. **covered** — The balanced cutoff was 0.8871, with held-out F1 of 0.7918.

### diabetes-mode-switch-and-shap

**Question** In the local Diabetes Prediction app, what happens to the model, predicted probability, label, and SHAP explanation when I switch operating modes for the same input?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3084.23 · retrieval 319.96 · generation 2764.217165997252
- Tokens · query input 32 · generation input 929 · generation output 212
- Estimated cost (USD) · total 0.00165139 · query 0.00000064 · generation 0.00165075

> Switching operating modes does not change the model: the app uses the same frozen HistGradientBoosting model artifact and only changes the decision threshold, with triage using 0.3631 and balanced using 0.8871. For the same input, the predicted probability stays the same, the SHAP explanation stays the same, and only the predicted label can change because the threshold is applied after scoring. &#91;1&#93; &#91;3&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — Both modes use the same frozen HistGradientBoosting artifact.
2. **covered** — The selected mode changes the threshold, which can change the binary label for the same input.
3. **covered** — The predicted probability stays the same.
4. **not covered** — The SHAP explanation stays the same because it explains the probability in the transformed feature space.

### diabetes-sagemaker-threshold-artifact

**Question** How does thresholds.json get from SageMaker training into evaluation and inference, and do the two scripts agree when the positive-class probability exactly equals the cutoff?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2812.89 · retrieval 481.14 · generation 2331.705293036066
- Tokens · query input 30 · generation input 1540 · generation output 244
- Estimated cost (USD) · total 0.0022536 · query 0.0000006 · generation 0.002253

> During training, the SageMaker training entry point writes thresholds.json into the model directory alongside model.joblib and metadata.json. The evaluation job and the inference endpoint both load thresholds.json from the model archive at the configured S3 path models/model.tar.gz, so the same saved thresholds file is consumed by both later stages. &#91;1&#93;
>
> The two scripts do not agree at the exact cutoff: inference predicts positive when the positive-class probability is greater than or equal to the threshold, while evaluation uses a strict greater-than comparison. So if the probability exactly equals the cutoff, inference labels it positive and evaluation does not. &#91;1&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — sm&#95;train.py writes the fixed triage and balanced thresholds to thresholds.json alongside the model artifacts.
2. **covered** — sm&#95;evaluate.py reads the thresholds from the model archive.
3. **not covered** — sm&#95;inference.py loads thresholds.json with the model and chooses the cutoff using the first row's mode for the batch.
4. **covered** — Inference treats equality as positive using &#62;=, while evaluation uses &#62;.

### celebrity-scratch-cnn-and-optimizer

**Question** How did the first Celebrity Faces scratch CNN behave, and what did the comparison of Adam, RMSprop, and momentum SGD show?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9333333333333333
- Latency (ms) · total 1689.10 · retrieval 320.98 · generation 1368.0754069937393
- Tokens · query input 26 · generation input 996 · generation output 201
- Estimated cost (USD) · total 0.00165202 · query 0.00000052 · generation 0.0016515

> The first scratch CNN trained with image augmentation and Adam showed decreasing training and validation loss, which indicated it was learning, but training converged slowly, validation accuracy fluctuated, and its generalization was not trustworthy enough for deployment needs. &#91;1&#93;
>
> In the optimizer comparison on a deeper CNN, Adam learned fastest, converged most smoothly, and reached the highest validation accuracy; RMSprop behaved similarly but with noisier validation results; and momentum SGD learned much more slowly, needed more epochs, and had lower validation performance. &#91;1&#93;

Required facts: 3/5 judged facts covered · 5/5 reviewed.

1. **not covered** — The initial network used 32- and 64-filter convolutional blocks with global average pooling and a dense head.
2. **covered** — Its losses decreased, but training converged slowly and validation accuracy fluctuated.
3. **covered** — Adam learned fastest, converged most smoothly, and gave the highest validation accuracy in the reported comparison.
4. **covered** — RMSprop had noisier validation behavior, while momentum SGD learned more slowly and had lower validation performance.
5. **not covered** — The optimizer change did not overcome the difficulty of learning robust features from this dataset.

### celebrity-regularization-tradeoffs

**Question** In Celebrity Faces Experiment 3, what did dropout and stronger augmentation change on their own, and what happened when they were combined?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2200.32 · retrieval 400.79 · generation 1799.4841479230672
- Tokens · query input 26 · generation input 846 · generation output 225
- Estimated cost (USD) · total 0.00164752 · query 0.00000052 · generation 0.001647

> Dropout on its own reduced overfitting and narrowed the training-validation gap, without any separate reported effect on training difficulty. &#91;1&#93;
>
> Stronger augmentation on its own made training harder, delayed overfitting, and improved robustness. &#91;1&#93;
>
> When dropout and stronger augmentation were combined, they gave the best reported balance between learning and generalization, but the model still struggled to learn useful visual features from the dataset. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — Dropout alone reduced overfitting and narrowed the training–validation gap.
2. **covered** — Stronger augmentation alone made training harder, delayed overfitting, and improved robustness.
3. **covered** — The combination gave the best reported balance between learning and generalization, while feature learning remained limited.

### celebrity-framework-and-transfer-learning

**Question** What did the PyTorch Lightning port show about framework choice, and what experiment did Celebrity Faces propose next?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2020.11 · retrieval 411.30 · generation 1608.7264199741185
- Tokens · query input 22 · generation input 878 · generation output 174
- Estimated cost (USD) · total 0.00144194 · query 0.00000044 · generation 0.0014415

> The PyTorch Lightning port showed that the TensorFlow and PyTorch runs had similar learning curves and comparable performance, suggesting that framework choice was not the bottleneck. &#91;1&#93; &#91;3&#93;
>
> Celebrity Faces proposed next to test transfer learning by using an ImageNet-pretrained backbone as a feature extractor and training a 10-class classifier on top, then comparing validation performance with the scratch baseline. &#91;4&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Experiment 4 ported the best TensorFlow scratch configuration to PyTorch with PyTorch Lightning, retaining dropout and stronger augmentation.
2. **covered** — The two implementations had similar learning curves and comparable performance.
3. **not covered** — The reported pattern pointed to limited feature learning with the small dataset rather than framework choice.
4. **covered** — The proposed next experiment uses ImageNet-pretrained features for 10-class classification and compares validation performance with the scratch baseline.

### support-desk-boardlight-account-scope

**Question** Can a Support Desk operator use the implemented Boardlight workflow to verify that a customer's Pro subscription is active?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2385.74 · retrieval 457.46 · generation 1928.2144169555977
- Tokens · query input 22 · generation input 1124 · generation output 166
- Estimated cost (USD) · total 0.00159044 · query 0.00000044 · generation 0.00159

> No. The implemented Boardlight Support Desk flow can explain general account checks, but it cannot verify a customer's payment, subscription, or membership status, so it cannot be used to verify that a Pro subscription is active. &#91;1&#93; &#91;2&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The current operator workflow answers general Boardlight product questions with an unreviewed draft and versioned evidence, or an evidence gap.
2. **covered** — It cannot verify an individual customer's subscription, payment, or membership status.
3. **not covered** — Authorized account investigation and case workflows are planned.

### support-desk-lookup-and-abstention

**Question** What limits apply to lookup&#95;references, what can its citation checks establish, and what does a Boardlight operator get when the references are insufficient?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2546.80 · retrieval 455.03 · generation 2091.7044599773362
- Tokens · query input 28 · generation input 1373 · generation output 235
- Estimated cost (USD) · total 0.00208781 · query 0.00000056 · generation 0.00208725

> &#96;lookup&#95;references&#96; gives the agent versioned Boardlight v1 documentation packaged in the wheel and container. Each generation allows up to two lookups, and each lookup can use up to four sources. &#91;2&#93;
>
> The citation checks can verify marker and excerpt identity against the sent context, but they do not prove that the cited source actually supports the claim. More generally, citation validity can tell whether the citation matches the retrieved-and-sent excerpts, while a separate claim review is needed to judge whether those excerpts support the claim. &#91;1&#93; &#91;3&#93;
>
> When references are insufficient, the operator gets an explicit evidence gap explanation, a concrete next step, and an empty evidence list. &#91;2&#93; &#91;1&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — lookup&#95;references supplies packaged, versioned Boardlight v1 documentation.
2. **covered** — Each generation allows up to two lookups with up to four sources per lookup.
3. **covered** — The application checks citation references, and a passing check alone does not establish claim support.
4. **covered** — The current evidence-gap response explains the gap, gives a concrete next step, and returns an empty evidence list.

### support-desk-idempotency-and-linked-retry

**Question** When resending a Boardlight question, how does Support Desk distinguish reopening a saved draft, resubmitting the same UUID, and explicitly retrying a failed attempt?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2804.36 · retrieval 551.63 · generation 2252.653087954968
- Tokens · query input 34 · generation input 1325 · generation output 333
- Estimated cost (USD) · total 0.00249293 · query 0.00000068 · generation 0.00249225

> Reopening a saved draft is a UI/database action for the authenticated operator to page through and reopen their own saved questions, drafts, and evidence in Saved drafts, and it does not call the model again. &#91;2&#93; &#91;4&#93;
>
> Resubmitting the same UUID is treated as an idempotent exact repeat of the authenticated submission: Support Desk replays the stored terminal outcome without calling the model again, and if the reused UUID is paired with different input, the request is rejected. &#91;1&#93;
>
> An explicit retry is different from resubmitting the same UUID: it uses a new submission UUID, refers to a failed, timed-out, or cancelled attempt, remains under the original interaction, and only one direct retry is allowed for each attempt. &#91;1&#93;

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
- Latency (ms) · total 2394.61 · retrieval 335.92 · generation 2058.620104100555
- Tokens · query input 21 · generation input 1408 · generation output 272
- Estimated cost (USD) · total 0.00228042 · query 0.00000042 · generation 0.00228

> The evaluation found that a result could pass every structural check and still make a plainly wrong substantive claim, such as claiming 90 boards from BL-PLANS even though BL-PLANS actually sets a three-board limit. &#91;1&#93;
>
> It also found that a perfect Faithfulness score could still miss instruction-handling and clarification failures, like answering with both sets of link instructions instead of first clarifying which one applied. &#91;1&#93;
>
> In another case, a draft could score 1.00 even though human review rejected its implication that freeing one slot would let a Free workspace have six members. &#91;1&#93;

Required facts: 0/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The Q11 fixture passed the structural checks while claiming 90 boards from BL-PLANS, which says the limit is three.
2. **not covered** — The Q10 draft gave both sets of link instructions instead of first clarifying which applied, despite scoring 1.00 in both paid runs.
3. **not covered** — In the repeat run, human review rejected Q01's implication that a Free workspace could have six members despite a 1.00 Faithfulness score.

### lab-current-answer-path-and-agentic-plan

**Question** What does Portfolio Retrieval Lab currently do when a reviewer submits a question, and where do multi-turn chat and agentic retrieval fit in its roadmap?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2453.85 · retrieval 747.10 · generation 1706.6315698903054
- Tokens · query input 30 · generation input 1007 · generation output 219
- Estimated cost (USD) · total 0.00174135 · query 0.0000006 · generation 0.00174075

> When a reviewer submits a question, Portfolio Retrieval Lab currently sends it from Streamlit to FastAPI, resolves the active reviewed index in PostgreSQL with pgvector, ranks excerpts by cosine similarity with deterministic tie-breaking, sends up to five excerpts to generation, and returns either a cited answer or an abstention if the evidence is insufficient. &#91;1&#93;
>
> Multi-turn chat and agentic retrieval are not implemented yet in the current Slice 2 system. In the roadmap, Phase 4 adds deterministic multi-turn chat first, then compares it with a read-only retrieval agent that can decompose questions or retry under strict limits; Phase 5 then uses measured quality, latency, cost, and reliability to route requests to the least complex adequate path. &#91;2&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Streamlit sends the question to FastAPI through a typed client.
2. **not covered** — FastAPI searches the active PostgreSQL/pgvector build using exact cosine ranking and sends up to five excerpts to generation.
3. **covered** — The current assistant is single-turn and returns a cited answer or abstains when evidence is insufficient.
4. **covered** — Phase 4 plans deterministic multi-turn chat before comparing it with a bounded read-only retrieval agent.

### lab-index-activation-and-rollback

**Question** In Portfolio Retrieval Lab, what identifies an index build, and how can someone check, activate, or roll back a build without losing the previous one?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.875
- Latency (ms) · total 2980.92 · retrieval 389.70 · generation 2591.0711489850655
- Tokens · query input 31 · generation input 1214 · generation output 260
- Estimated cost (USD) · total 0.00208112 · query 0.00000062 · generation 0.0020805

> An index build is identified by a build ID that hashes the corpus version, chunking revision, embedding model, and dimensions. &#91;1&#93;
>
> Someone can check a candidate build by querying or benchmarking it by ID against the pinned evaluation cases before activating it. &#91;1&#93;
>
> Activation is explicit, and a failed build leaves the active pointer unchanged, so the previous build is still available; rollback is done by reactivating that prior build. &#91;1&#93;

Required facts: 3/5 judged facts covered · 5/5 reviewed.

1. **covered** — The build ID hashes the corpus version, chunking revision, embedding model, and embedding dimensions.
2. **not covered** — An existing build ID skips re-embedding.
3. **not covered** — A new build publishes metadata and chunks atomically, and a failed build leaves the active pointer unchanged.
4. **covered** — A candidate can be queried or benchmarked by ID before explicit activation.
5. **covered** — Rollback reactivates a prior build.

### lab-evaluation-retrieval-versus-generation

**Question** When the Lab's Phase 3 vector rerun covered more required facts than Phase 2, what changed, and how does the benchmark distinguish a retrieval miss from an answer omission?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9230769230769231
- Latency (ms) · total 3754.79 · retrieval 310.65 · generation 3444.0684189321473
- Tokens · query input 36 · generation input 1449 · generation output 448
- Estimated cost (USD) · total 0.00310347 · query 0.00000072 · generation 0.00310275

> The Phase 3 vector rerun covered more required facts even though the retrieved evidence did not change; the same ranked evidence ranges and sent excerpts were used, and the increase in coverage was attributed to answer quality changing rather than retrieval changing. In the reported comparison, required-fact coverage went from 29/42 to 34/42 while the evidence sent to generation stayed the same. &#91;1&#93; &#91;2&#93; &#91;3&#93;
>
> The benchmark separates a retrieval miss from an answer omission by checking both retrieval coverage and what was actually sent to generation. Recall@5 and sent-evidence coverage verify whether the expected evidence ranges are covered by retrieved hits or by the excerpts passed to the model, while required-fact review judges completeness against the saved answer. If a fact has support in the sent excerpts but is missing or only partially covered in the answer, it is treated as a generation omission; if the needed evidence is not in the retrieved or sent excerpts, it is a retrieval or context-cutoff miss. In the Phase 3 rerun, the remaining missing or partial facts all had support in the sent excerpts, so they were generation omissions, not retrieval misses. &#91;2&#93; &#91;4&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **covered** — Required-fact coverage rose from 29/42 to 34/42 with the same ranked evidence and sent excerpts.
2. **not covered** — Recall@5 measures coverage in the first five hits, while sent-evidence coverage measures the excerpts actually sent to generation.
3. **not covered** — The eight facts still missing or partial all had support in the sent excerpts, so they were generation omissions.

### compare-google-sign-in-and-group-authorization

**Question** After Google/Cognito sign-in, which component owns browser authentication in Support Desk and Portfolio Retrieval Lab, what credentials reach FastAPI, and which group does each API require?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3772.42 · retrieval 591.91 · generation 3180.4473309312016
- Tokens · query input 35 · generation input 1357 · generation output 529
- Estimated cost (USD) · total 0.00339895 · query 0.0000007 · generation 0.00339825

> In Support Desk, the ALB owns the browser authentication flow and session refresh after Google/Cognito sign-in, while Streamlit forwards the ALB headers &#96;x-amzn-oidc-data&#96; and &#96;x-amzn-oidc-accesstoken&#96; to FastAPI. FastAPI then requires membership in the &#96;reviewers&#96; group. &#91;2&#93;
>
> In Portfolio Retrieval Lab, Streamlit owns the OIDC authorization-code flow and the application session after Google/Cognito sign-in, and it forwards only the Cognito access token to FastAPI. FastAPI then requires membership in the &#96;operators&#96; group. &#91;1&#93;

Required facts: 0/5 judged facts covered · 5/5 reviewed.

1. **not covered** — Support Desk's Streamlit UI owns the OIDC browser sign-in and application session.
2. **not covered** — Support Desk forwards only the Cognito access token and requires the operators group.
3. **not covered** — Portfolio Retrieval Lab's ALB manages browser sign-in.
4. **not covered** — The Lab forwards both the ALB-signed identity assertion and the Cognito access token for verification.
5. **not covered** — The Lab requires matching subjects and membership in the reviewers group.

### compare-phoenix-failure-traces

**Question** What did the local Phoenix smoke checks show when a reference lookup failed in Support Desk versus when generation timed out in Portfolio Retrieval Lab?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2903.52 · retrieval 437.50 · generation 2465.9494790248573
- Tokens · query input 27 · generation input 858 · generation output 336
- Estimated cost (USD) · total 0.00215604 · query 0.00000054 · generation 0.0021555

> In Support Desk, the rejected reference-lookup smoke check showed the tool span recording lookup&#95;failed and the request returning HTTP 502. &#91;2&#93;
>
> In Portfolio Retrieval Lab, the local smoke check with synthetic provider responses showed a cited HTTP 200 and a forced generation timeout returning HTTP 504. &#91;1&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Support Desk links the POST /questions request, agent run, and reference lookup tool spans.
2. **covered** — The rejected lookup recorded lookup&#95;failed on the tool span and returned HTTP 502.
3. **not covered** — The Lab links UI and API activity across retrieval and generation, with a trace ID in the API request&#95;completed log.
4. **not covered** — The Lab's forced generation timeout returned HTTP 504, appeared in a five-span trace, and incremented the provider timeout metric.

### compare-dvc-and-mlflow-use

**Question** Both Diabetes Prediction and Celebrity Faces use DVC and MLflow. What data does each project version, and what does each record or publish through MLflow?

- Expected answered. Observed abstained (`model_abstained`).
- Recall 0.5 · citations — · outcome match fail · Faithfulness `abstained`
- Latency (ms) · total 1850.28 · retrieval 334.10 · generation 1516.1732790293172
- Tokens · query input 31 · generation input 831 · generation output 207
- Estimated cost (USD) · total 0.00155537 · query 0.00000062 · generation 0.00155475

> I don't have enough evidence in the portfolio to answer that question.

Required facts: 4 unavailable for review (no answer).

1. Diabetes Prediction versions its prepared dataset splits with DVC.
2. Diabetes Prediction tracks experiments and registers the final model in MLflow.
3. Celebrity Faces versions its prepared image data with DVC, including the 800-image training split.
4. Celebrity Faces uses MLflow to track training runs. Its TensorFlow baseline uses autologging and saves the learning-curve plot as a run artifact.

### boardlight-refund-window

**Question** How many days after a Boardlight Pro payment can a customer request a refund?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1926.18 · retrieval 566.32 · generation 1359.8495230544358
- Tokens · query input 16 · generation input 1007 · generation output 58
- Estimated cost (USD) · total 0.00101657 · query 0.00000032 · generation 0.00101625

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### characters-standalone-release-date

**Question** On what date will Chat Buddy Characters launch as a standalone application?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1592.48 · retrieval 472.56 · generation 1119.9099769582972
- Tokens · query input 13 · generation input 1090 · generation output 42
- Estimated cost (USD) · total 0.00100676 · query 0.00000026 · generation 0.0010065

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### celebrity-pretrained-held-out-accuracy

**Question** What held-out test accuracy did the ImageNet-pretrained classifier achieve in Celebrity Faces?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1312.78 · retrieval 314.64 · generation 998.1215520529076
- Tokens · query input 17 · generation input 871 · generation output 70
- Estimated cost (USD) · total 0.00096859 · query 0.00000034 · generation 0.00096825

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### diabetes-live-sagemaker-endpoint-url

**Question** What is the current public HTTPS URL of the deployed Diabetes Prediction SageMaker inference endpoint?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1440.35 · retrieval 324.63 · generation 1115.6999240629375
- Tokens · query input 17 · generation input 1331 · generation output 49
- Estimated cost (USD) · total 0.00121909 · query 0.00000034 · generation 0.00121875

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.
