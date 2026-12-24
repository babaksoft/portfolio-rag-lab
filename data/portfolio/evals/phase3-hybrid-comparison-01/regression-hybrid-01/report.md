# Evaluation report

Index `a7dca16f6c66f2250d30c9a37dcd5e5c6f5df3beff6cbaa9b0fd07470b4b87b0` · 27 cases · 0 execution errors · Retrieval `hybrid` (top 5)

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 0.9855072463768116 | 23 |
| Citation validity | 1.0 | 23 |
| Outcome accuracy | 1.0 | 27 |
| Faithfulness | 0.9749780412823891 | 23 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.05480570 (27/27 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "7cf9f5cf79fbb942fe55f21d61e21d3bd21dc9d2c0da7b548e69221e00492137",
  "dataset_sha256": "5adf997d1e9c2fdb289d1c0704a8e83bb7f2316cd987382ba2209271dd2de2ff",
  "cases_sha256": "cd400b17ab151dcd6fee532b7989b8312b06945dc2dc2a585dd5b4c206738184",
  "cases": {}
}
```

## Cases

### chat-context-budget

**Question** When a general Chat conversation approaches the selected model's context limit, what stays in the prompt and what can be dropped?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3897.09 · retrieval 1294.22 · generation 2602.8057240182534
- Tokens · query input 24 · generation input 1064 · generation output 282
- Estimated cost (USD) · total 0.00206748 · query 0.00000048 · generation 0.002067

> As the Chat conversation approaches the selected model’s context limit, the current input stays in the prompt exactly once, along with the active conversation summary and the configured minimum of recent uncovered complete turns when those are mandatory. Chat also tries to include active memories in most-recently-updated order and then additional uncovered turns newest first, as long as they fit. &#91;1&#93;
>
> What can be dropped are oversized optional items, which are skipped whole. Older uncovered complete turns can also be compressed into the prior summary, leaving only the recent verbatim turns in the prompt. Pending, failed, interrupted, and partial output never enters the history context. &#91;1&#93; &#91;2&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Prompt capacity reserves space for the requested or default output and fixed prompt overhead.
2. **covered** — The current input appears once. An active summary and the configured minimum of recent uncovered complete turns are mandatory when present.
3. **covered** — Active memories are tried by most recent update, followed by extra uncovered turns newest first. Optional items that do not fit are skipped whole.
4. **not covered** — Incomplete output is excluded and the response provider is not called if mandatory context still cannot fit.

### chat-summary-and-memory

**Question** What is the difference between a rolling summary and an extracted memory in general Chat, and can either reach Characters?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3698.48 · retrieval 385.49 · generation 3312.9311120137572
- Tokens · query input 22 · generation input 1191 · generation output 407
- Estimated cost (USD) · total 0.00272519 · query 0.00000044 · generation 0.00272475

> In general Chat, a rolling summary is a compressed account of a conversation’s completed history, not a verbatim transcript or a shared memory. An extracted memory is created from the exact committed user/assistant pair, and each memory has a stable ID, revisions, and provenance back to its source turn or correction. &#91;1&#93; &#91;3&#93;
>
> Neither Chat rolling summaries nor Chat extracted memories reach Characters. The excerpts say Characters never receives Chat memories or summaries, with the areas kept separate by their own prompts, repositories, provider configuration, schemas, migrations, and no cross-area imports or queries. &#91;1&#93;
>
> Within Characters, the Ongoing continuity mode uses a rolling summary and no extracted long-term memory, while Storyline and Timeline have branch- and time-aware extracted memory. &#91;2&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The rolling summary compresses older completed turns within one conversation and records the newest assistant message covered.
2. **not covered** — Extraction uses the exact committed user and assistant turn. Current active memory revisions are eligible across Chat conversations as the prompt budget allows.
3. **covered** — Characters receives neither general Chat summaries nor general Chat memories.

### chat-memory-lifecycle

**Question** What happens to extracted Chat memories when their source conversation is deleted, and how can a user remove a memory?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2384.53 · retrieval 451.38 · generation 1933.0990209709853
- Tokens · query input 22 · generation input 1229 · generation output 206
- Estimated cost (USD) · total 0.00184919 · query 0.00000044 · generation 0.00184875

> If a source conversation is deleted, its summaries are removed, but extracted memories remain intact and their source is marked unavailable. &#91;1&#93;
>
> A user can remove a memory by excluding it reversibly, or by permanently purging its revision history and provenance. &#91;1&#93;

Required facts: 2/3 judged facts covered · 3/3 reviewed.

1. **covered** — Deleting the conversation removes its summaries and leaves its extracted memories with their source marked unavailable.
2. **not covered** — A user can reversibly exclude or reactivate a memory.
3. **covered** — Permanently purging a memory removes its revision history and provenance.

### characters-continuity-modes

**Question** How does Chat Buddy Characters handle history differently in Ongoing, Storyline, and Timeline?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9333333333333333
- Latency (ms) · total 2110.66 · retrieval 352.52 · generation 1758.0888159573078
- Tokens · query input 18 · generation input 1029 · generation output 300
- Estimated cost (USD) · total 0.00212211 · query 0.00000036 · generation 0.00212175

> Ongoing is one continuous, branchable conversation that keeps only a rolling summary and does not use extracted long-term memory. Storyline is a named sequence of scenes where users can retry, choose alternatives, or branch from the latest scene, but branching from an older scene after later history exists requires a reviewed, independent fork. Timeline organizes interaction by day: a day is created when interaction begins using the local timezone, only the latest open day can be retried or branched, closed days are readable but immutable, and it uses only the current day’s transcript as short-term history while eligible memory and evolution carry across days. &#91;1&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — Ongoing is continuous and branchable, keeps a rolling summary, and has no extracted long-term memory.
2. **covered** — Storyline organizes a continuity into scenes. Branching from an older scene with later history requires a reviewed independent fork.
3. **covered** — Timeline creates days using the captured timezone as interaction begins. Closed days are readable, with retry and branching confined to the latest open day.
4. **covered** — Only the current day's transcript supplies Timeline short-term history. Eligible memory and evolution carry across days.

### characters-evolution-acceptance

**Question** How does an accepted relationship change in Characters go from a completed selected turn to durable state?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3268.39 · retrieval 296.11 · generation 2972.216114983894
- Tokens · query input 18 · generation input 1304 · generation output 373
- Estimated cost (USD) · total 0.00265686 · query 0.00000036 · generation 0.0026565

> An accepted relationship change starts when the visible persona reply is committed and &#96;EvolutionEffectService.process&#96; confirms that it directly follows its user message on the owning continuity’s selected path. The system then reserves one idempotent effect, selects a bounded snapshot, and turns the structured provider output into typed commands that must cite the new turn. &#91;1&#93;
>
> Next, the proposal is validated atomically for provenance, scope, source, revisions, evidence eligibility, bounds, duplicate targets, current values, intent, boundaries, legal transitions, thresholds, and persona-core compatibility. If the proposal is valid and accepted, &#96;DbEvolutionRepository.complete&#96; commits the terminal effect and writes one immutable event per command plus both projection caches in a single transaction. &#91;1&#93;
>
> After that commit, &#96;EvolutionProjectionService&#96; replays the accepted events in deterministic order from the reviewed relationship state, using only the selected evidence. This replay rebuilds the projections, which are described as durable caches rather than the source of truth. &#91;1&#93;
>
> The resulting durable relationship state can then be inspected on the continuity page through Relationship evolution, which compares the starting and current state, shows milestones and active adaptations, and exposes the exact user/persona exchanges behind the inference. &#91;2&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — The service verifies the completed turn on the selected path and reserves an idempotent effect for the persona checkpoint.
2. **covered** — The strategy receives a bounded snapshot and proposes typed changes, each citing the new turn.
3. **not covered** — Application validation checks evidence and policy and rejects a failed proposal as a whole. A valid empty proposal records no change.
4. **covered** — Acceptance commits the terminal effect, an immutable event per command, and both projection caches in one transaction.

### characters-evolution-replay-and-correction

**Question** What happens to a Characters persona adaptation when I switch branches, and how can I inspect or correct it?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3176.80 · retrieval 462.62 · generation 2714.091461035423
- Tokens · query input 21 · generation input 1363 · generation output 327
- Estimated cost (USD) · total 0.00249417 · query 0.00000042 · generation 0.00249375

> When you switch branches or saved alternatives, a persona adaptation can become inactive because every cited exchange must remain selected; switching to a saved alternative can deactivate the event, and switching back can restore its eligibility. The replay is rebuilt from the reviewed relationship and the selected evidence, so adaptations follow the chosen branch rather than changing the authored persona. &#91;1&#93; &#91;3&#93;
>
> To inspect it, open the continuity page, expand Relationship evolution, and compare the starting and current state. That view shows milestones, active adaptations, the exact user/persona exchanges behind an inference, and diagnostics that distinguish selected evidence from the active interpretation and any rejected effects. &#91;1&#93;
>
> To correct it, on an active continuity you can exclude, replace, or restore the interpretation. That appends a correction and rebuilds future context without editing the original event, transcript, or authored persona. &#91;1&#93; &#91;4&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Replay starts from the reviewed starting relationship and no adaptations, using accepted events whose exact cited exchanges remain selected.
2. **covered** — Switching branches can deactivate an event and reselecting its evidence can restore eligibility.
3. **covered** — The Relationship evolution panel exposes active adaptations and the supporting user and persona exchanges.
4. **covered** — On an active continuity, excluding, replacing, or restoring an interpretation appends a correction and leaves the original event and transcript intact.

### diabetes-data-cleaning-and-splits

**Question** How did Diabetes Prediction clean the dataset, and which split was used for exploration, choosing thresholds, and reporting the final results?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2542.32 · retrieval 347.45 · generation 2194.8094019899145
- Tokens · query input 25 · generation input 1458 · generation output 214
- Estimated cost (USD) · total 0.0020570 · query 0.0000005 · generation 0.0020565

> The dataset was cleaned by removing 3,854 duplicate rows and then 182 rows with conflicting labels, reducing it from 100,000 to 95,964 records. The excerpts do not specify the exact rule used to identify the conflicting labels. &#91;2&#93;
>
> Exploratory analysis was limited to the training split, which was 80% of the data. &#91;2&#93;
>
> The validation split, which was 10% of the data, was used to compare probability thresholds and select operating points; the held-out test split, also 10%, was used for final reporting of results. &#91;2&#93; &#91;4&#93;
>
> The final results were reported on the held-out test split using thresholds chosen on validation. &#91;4&#93; &#91;1&#93;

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
- Latency (ms) · total 2352.56 · retrieval 339.52 · generation 2012.9814780084416
- Tokens · query input 41 · generation input 1647 · generation output 272
- Estimated cost (USD) · total 0.00246007 · query 0.00000082 · generation 0.00245925

> For the HistGradientBoosting model, Diabetes Prediction selected a cutoff of 0.3631 for triage and 0.8871 for balanced mode. The triage policy had to meet recall at least 0.96 and precision at least 0.25, while the balanced policy had to meet F1 at least 0.68. &#91;3&#93; &#91;4&#93; &#91;5&#93;
>
> On the held-out test split, triage at threshold 0.3631 achieved recall 0.9607, precision 0.4024, and F1 0.5672. Balanced at threshold 0.8871 achieved recall 0.6663, precision 0.9756, and F1 0.7918. &#91;3&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — The triage policy required recall of at least 0.96 and precision of at least 0.25.
2. **covered** — The triage cutoff was 0.3631, with held-out recall 0.9607 and precision 0.4024.
3. **covered** — The balanced policy required F1 of at least 0.68.
4. **covered** — The balanced cutoff was 0.8871, with held-out F1 of 0.7918.

### diabetes-mode-switch-and-shap

**Question** In the local Diabetes Prediction app, what happens to the model, predicted probability, label, and SHAP explanation when I switch operating modes for the same input?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 4710.24 · retrieval 299.74 · generation 4410.4512189514935
- Tokens · query input 32 · generation input 1392 · generation output 230
- Estimated cost (USD) · total 0.00207964 · query 0.00000064 · generation 0.002079

> In the local app, switching operating modes does not change the model itself: both modes use the same frozen HistGradientBoosting model artifact exported from MLflow, and the mode is chosen by a query parameter rather than by loading a different model. &#91;1&#93;
>
> For the same input, switching between triage and balanced can change the predicted label because the threshold changes, but it does not change the predicted probability. &#91;1&#93;
>
> For the same input, switching modes also does not change the SHAP explanation; the explanation stays the same because the threshold is applied after scoring. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — Both modes use the same frozen HistGradientBoosting artifact.
2. **covered** — The selected mode changes the threshold, which can change the binary label for the same input.
3. **covered** — The predicted probability stays the same.
4. **not covered** — The SHAP explanation stays the same because it explains the probability in the transformed feature space.

### diabetes-sagemaker-threshold-artifact

**Question** How does thresholds.json get from SageMaker training into evaluation and inference, and do the two scripts agree when the positive-class probability exactly equals the cutoff?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 4009.04 · retrieval 350.14 · generation 3658.8585230056196
- Tokens · query input 30 · generation input 1600 · generation output 398
- Estimated cost (USD) · total 0.0029916 · query 0.0000006 · generation 0.002991

> In SageMaker training, the entry point writes thresholds.json into the model directory alongside model.joblib and metadata.json. Evaluation and inference then read those files from the model archive at the configured S3 path models/model.tar.gz: evaluation loads the pipeline, metadata, and thresholds from the archive, and inference loads model.joblib and thresholds.json together from the same archive. The supplied material does not show the copy step that would move the training output into that fixed S3 location, only that both later steps are configured to consume it from there. &#91;1&#93;
>
> The two scripts do not agree at the exact cutoff. Inference predicts positive when the positive-class probability is greater than or equal to the threshold, while evaluation uses a strict greater-than comparison, so a probability exactly equal to the cutoff is positive in inference but not in evaluation. &#91;1&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — sm&#95;train.py writes the fixed triage and balanced thresholds to thresholds.json alongside the model artifacts.
2. **covered** — sm&#95;evaluate.py reads the thresholds from the model archive.
3. **not covered** — sm&#95;inference.py loads thresholds.json with the model and chooses the cutoff using the first row's mode for the batch.
4. **covered** — Inference treats equality as positive using &#62;=, while evaluation uses &#62;.

### celebrity-scratch-cnn-and-optimizer

**Question** How did the first Celebrity Faces scratch CNN behave, and what did the comparison of Adam, RMSprop, and momentum SGD show?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1827.19 · retrieval 455.38 · generation 1371.7673539649695
- Tokens · query input 26 · generation input 1138 · generation output 163
- Estimated cost (USD) · total 0.00158752 · query 0.00000052 · generation 0.001587

> The first scratch CNN baseline, trained with image augmentation and Adam, saw both training and validation loss decrease, but training was slow and validation accuracy fluctuated, so its generalization was unstable and performance stayed below deployment needs. &#91;1&#93;
>
> In the optimizer comparison on a deeper CNN, Adam learned fastest and most smoothly and achieved the highest validation accuracy, RMSprop converged similarly but with noisier validation behavior, and momentum SGD learned much more slowly, needed more epochs, and had lower validation performance. &#91;1&#93;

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
- Latency (ms) · total 2268.99 · retrieval 294.89 · generation 1974.0366010228172
- Tokens · query input 26 · generation input 1111 · generation output 150
- Estimated cost (USD) · total 0.00150877 · query 0.00000052 · generation 0.00150825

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
- Latency (ms) · total 2044.77 · retrieval 449.21 · generation 1595.5102989682928
- Tokens · query input 22 · generation input 1260 · generation output 151
- Estimated cost (USD) · total 0.00162494 · query 0.00000044 · generation 0.0016245

> The PyTorch Lightning port showed that the TensorFlow and PyTorch runs had similar learning curves and comparable performance, suggesting that framework choice was not the bottleneck. &#91;1&#93;
>
> Celebrity Faces proposed next doing transfer learning: test an ImageNet-pretrained backbone as a feature extractor and train a 10-class classifier on top, then compare validation performance with the scratch baseline. &#91;3&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Experiment 4 ported the best TensorFlow scratch configuration to PyTorch with PyTorch Lightning, retaining dropout and stronger augmentation.
2. **covered** — The two implementations had similar learning curves and comparable performance.
3. **not covered** — The reported pattern pointed to limited feature learning with the small dataset rather than framework choice.
4. **covered** — The proposed next experiment uses ImageNet-pretrained features for 10-class classification and compares validation performance with the scratch baseline.

### support-desk-boardlight-account-scope

**Question** Can a Support Desk operator use the implemented Boardlight workflow to verify that a customer's Pro subscription is active?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2407.11 · retrieval 346.57 · generation 2060.5067280121148
- Tokens · query input 22 · generation input 1345 · generation output 183
- Estimated cost (USD) · total 0.00183269 · query 0.00000044 · generation 0.00183225

> No. The implemented flow can explain general account checks, but it cannot verify a customer's payment, subscription, or membership status, and authorized account investigation remains planned rather than implemented. &#91;2&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The current operator workflow answers general Boardlight product questions with an unreviewed draft and versioned evidence, or an evidence gap.
2. **covered** — It cannot verify an individual customer's subscription, payment, or membership status.
3. **not covered** — Authorized account investigation and case workflows are planned.

### support-desk-lookup-and-abstention

**Question** What limits apply to lookup&#95;references, what can its citation checks establish, and what does a Boardlight operator get when the references are insufficient?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9090909090909091
- Latency (ms) · total 2079.38 · retrieval 299.95 · generation 1779.370243079029
- Tokens · query input 28 · generation input 1478 · generation output 219
- Estimated cost (USD) · total 0.00209456 · query 0.00000056 · generation 0.002094

> &#96;lookup&#95;references&#96; is limited to up to two lookups per generation, with up to four sources per lookup, and it supplies versioned Boardlight v1 documentation packaged in the wheel and container. &#91;2&#93;
>
> Its citation checks can verify citation references against the sent context, including marker and excerpt identity, but they do not prove that a cited source actually supports the claim. &#91;2&#93; &#91;3&#93;
>
> When the references are insufficient, a Boardlight operator gets an unreviewed draft that explains the evidence gap, gives a concrete next step, and returns an empty evidence list. &#91;2&#93; &#91;4&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — lookup&#95;references supplies packaged, versioned Boardlight v1 documentation.
2. **covered** — Each generation allows up to two lookups with up to four sources per lookup.
3. **covered** — The application checks citation references, and a passing check alone does not establish claim support.
4. **covered** — The current evidence-gap response explains the gap, gives a concrete next step, and returns an empty evidence list.

### support-desk-idempotency-and-linked-retry

**Question** When resending a Boardlight question, how does Support Desk distinguish reopening a saved draft, resubmitting the same UUID, and explicitly retrying a failed attempt?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2460.86 · retrieval 303.70 · generation 2157.0635550888255
- Tokens · query input 34 · generation input 1325 · generation output 273
- Estimated cost (USD) · total 0.00222293 · query 0.00000068 · generation 0.00222225

> Reopening a saved draft means the authenticated operator pages through Saved drafts and reopens only their own saved questions, drafts, and evidence, without another model call. &#91;1&#93; &#91;3&#93;
>
> Resubmitting the same UUID is treated as an idempotent exact repeat: it replays the stored terminal outcome without calling the model again, and if the UUID is reused with different input, the request is rejected. &#91;2&#93;
>
> An explicit retry is different from a repeat submission: it uses a new submission UUID, points to a failed, timed-out, or cancelled attempt, stays under the original interaction, and only one direct retry is allowed for each attempt. &#91;2&#93;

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
- Latency (ms) · total 2530.36 · retrieval 314.72 · generation 2215.6013519270346
- Tokens · query input 21 · generation input 1409 · generation output 236
- Estimated cost (USD) · total 0.00211917 · query 0.00000042 · generation 0.00211875

> The evaluation found that structural checks and a perfect Faithfulness score could still miss instruction-handling problems, such as answering with the wrong links instead of first clarifying which instructions applied. In the repeat run, Q10 scored 1.00 even though human review found that it gave both sets of link instructions rather than resolving the ambiguity first. &#91;1&#93;

Required facts: 0/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The Q11 fixture passed the structural checks while claiming 90 boards from BL-PLANS, which says the limit is three.
2. **not covered** — The Q10 draft gave both sets of link instructions instead of first clarifying which applied, despite scoring 1.00 in both paid runs.
3. **not covered** — In the repeat run, human review rejected Q01's implication that a Free workspace could have six members despite a 1.00 Faithfulness score.

### lab-current-answer-path-and-agentic-plan

**Question** What does Portfolio Retrieval Lab currently do when a reviewer submits a question, and where do multi-turn chat and agentic retrieval fit in its roadmap?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9583333333333334
- Latency (ms) · total 3327.16 · retrieval 313.49 · generation 3013.5989440605044
- Tokens · query input 30 · generation input 1386 · generation output 374
- Estimated cost (USD) · total 0.0027231 · query 0.0000006 · generation 0.0027225

> When a reviewer submits a question, the current Portfolio Retrieval Lab path is a single-turn workflow: Streamlit sends the question to FastAPI, FastAPI resolves the active reviewed index in PostgreSQL with pgvector, ranks excerpts by exact cosine similarity with deterministic tie-breaking, sends up to five excerpts to generation, and the assistant returns a cited answer or abstains if the evidence is insufficient. &#91;2&#93;
>
> In the roadmap, deterministic multi-turn chat comes first in Phase 4. After that, the Lab will compare it on the same corpus and conversations with a single read-only retrieval agent that can decompose questions or retry within strict time, token, iteration, and tool limits. &#91;1&#93;
>
> Phase 5 then uses measured quality, latency, cost, and reliability to route requests to the least complex adequate path and verify the final cloud deployment. Enhanced retrieval, multi-turn chat, agentic retrieval, and routing are not implemented through Slice 2. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Streamlit sends the question to FastAPI through a typed client.
2. **covered** — FastAPI searches the active PostgreSQL/pgvector build using exact cosine ranking and sends up to five excerpts to generation.
3. **covered** — The current assistant is single-turn and returns a cited answer or abstains when evidence is insufficient.
4. **covered** — Phase 4 plans deterministic multi-turn chat before comparing it with a bounded read-only retrieval agent.

### lab-index-activation-and-rollback

**Question** In Portfolio Retrieval Lab, what identifies an index build, and how can someone check, activate, or roll back a build without losing the previous one?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8888888888888888
- Latency (ms) · total 2331.74 · retrieval 351.35 · generation 1980.3274030564353
- Tokens · query input 31 · generation input 1213 · generation output 135
- Estimated cost (USD) · total 0.00151787 · query 0.00000062 · generation 0.00151725

> An index build is identified by a build ID, which is computed by hashing the corpus version, chunking revision, embedding model, and dimensions. &#91;1&#93;
>
> Someone can check or benchmark a candidate build by its ID against the pinned evaluation cases before activating it explicitly. &#91;1&#93;
>
> If a build fails, the active pointer stays unchanged, so the previous active build remains in place. &#91;1&#93;
>
> Rollback is done by reactivating a prior build, rather than rebuilding over it. &#91;1&#93;

Required facts: 3/5 judged facts covered · 5/5 reviewed.

1. **covered** — The build ID hashes the corpus version, chunking revision, embedding model, and embedding dimensions.
2. **not covered** — An existing build ID skips re-embedding.
3. **not covered** — A new build publishes metadata and chunks atomically, and a failed build leaves the active pointer unchanged.
4. **covered** — A candidate can be queried or benchmarked by ID before explicit activation.
5. **covered** — Rollback reactivates a prior build.

### lab-evaluation-retrieval-versus-generation

**Question** When the Lab's Phase 3 vector rerun covered more required facts than Phase 2, what changed, and how does the benchmark distinguish a retrieval miss from an answer omission?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8181818181818182
- Latency (ms) · total 3106.49 · retrieval 353.22 · generation 2753.1983780208975
- Tokens · query input 36 · generation input 1449 · generation output 388
- Estimated cost (USD) · total 0.00283347 · query 0.00000072 · generation 0.00283275

> In the Phase 3 clean vector rerun, the retrieval did not change: it used the same ranked evidence ranges and the same sent excerpts as Phase 2, with identical retrieved evidence. What changed was the answer generation quality, which improved required-fact coverage from 29/42 to 34/42. &#91;1&#93; &#91;2&#93;
>
> The benchmark distinguishes a retrieval miss from an answer omission by checking whether the required fact is supported in the saved sent excerpts. If the fact is missing because the evidence was not retrieved or not passed to generation, that is a retrieval or context-cutoff miss; if the fact is supported in the sent excerpts but not covered in the answer, it is a generation omission. The report says the remaining missing or partial facts in Phase 3 were supported in the sent excerpts, so they were omissions rather than retrieval misses. &#91;1&#93; &#91;3&#93; &#91;4&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **covered** — Required-fact coverage rose from 29/42 to 34/42 with the same ranked evidence and sent excerpts.
2. **not covered** — Recall@5 measures coverage in the first five hits, while sent-evidence coverage measures the excerpts actually sent to generation.
3. **not covered** — The eight facts still missing or partial all had support in the sent excerpts, so they were generation omissions.

### compare-google-sign-in-and-group-authorization

**Question** After Google/Cognito sign-in, which component owns browser authentication in Support Desk and Portfolio Retrieval Lab, what credentials reach FastAPI, and which group does each API require?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9166666666666666
- Latency (ms) · total 3124.56 · retrieval 319.83 · generation 2804.675535997376
- Tokens · query input 35 · generation input 1330 · generation output 363
- Estimated cost (USD) · total 0.0026317 · query 0.0000007 · generation 0.002631

> In Support Desk, Streamlit owns the browser authentication flow: it handles the OIDC authorization-code flow and the application session, receives the redirect at &#96;/oauth2callback&#96;, and forwards only the Cognito access token to FastAPI. FastAPI requires membership in the &#96;operators&#96; group. &#91;2&#93;
>
> In Portfolio Retrieval Lab, the ALB owns browser authentication: it manages browser sign-in and session refresh before forwarding normal UI traffic. Streamlit forwards the &#96;x-amzn-oidc-data&#96; and &#96;x-amzn-oidc-accesstoken&#96; headers to FastAPI, and FastAPI requires the &#96;reviewers&#96; group. &#91;1&#93;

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
- Latency (ms) · total 2680.40 · retrieval 347.46 · generation 2332.8472290886566
- Tokens · query input 27 · generation input 1307 · generation output 227
- Estimated cost (USD) · total 0.00200229 · query 0.00000054 · generation 0.00200175

> In Support Desk, the local Phoenix smoke check for a failed reference lookup recorded &#96;lookup&#95;failed&#96; in the tool span and the request returned HTTP 502. &#91;1&#93;
>
> In Portfolio Retrieval Lab, the local smoke check for a forced generation timeout returned HTTP 504, and the test produced a five-span trace that matched the API log by trace and correlation ID. &#91;2&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Support Desk links the POST /questions request, agent run, and reference lookup tool spans.
2. **covered** — The rejected lookup recorded lookup&#95;failed on the tool span and returned HTTP 502.
3. **not covered** — The Lab links UI and API activity across retrieval and generation, with a trace ID in the API request&#95;completed log.
4. **not covered** — The Lab's forced generation timeout returned HTTP 504, appeared in a five-span trace, and incremented the provider timeout metric.

### compare-dvc-and-mlflow-use

**Question** Both Diabetes Prediction and Celebrity Faces use DVC and MLflow. What data does each project version, and what does each record or publish through MLflow?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2086.63 · retrieval 326.45 · generation 1760.1114659337327
- Tokens · query input 31 · generation input 1089 · generation output 288
- Estimated cost (USD) · total 0.00211337 · query 0.00000062 · generation 0.00211275

> In the Diabetes Prediction project, DVC versions the prepared dataset as the three split files in the &#96;prepared&#96; directory, and MLflow logs all three dataset splits along with experiment parameters, metrics, and artifacts; the final model is also registered in the MLflow Model Registry. &#91;1&#93; &#91;2&#93;
>
> In the Celebrity Faces project, DVC versions the prepared image data, including the 800-image training split, and MLflow tracks training runs; the TensorFlow baseline also uses autologging and saves its learning-curve plot as a run artifact. &#91;3&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — Diabetes Prediction versions its prepared dataset splits with DVC.
2. **covered** — Diabetes Prediction tracks experiments and registers the final model in MLflow.
3. **covered** — Celebrity Faces versions its prepared image data with DVC, including the 800-image training split.
4. **covered** — Celebrity Faces uses MLflow to track training runs. Its TensorFlow baseline uses autologging and saves the learning-curve plot as a run artifact.

### boardlight-refund-window

**Question** How many days after a Boardlight Pro payment can a customer request a refund?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1406.54 · retrieval 339.83 · generation 1066.6934880428016
- Tokens · query input 16 · generation input 1229 · generation output 61
- Estimated cost (USD) · total 0.00119657 · query 0.00000032 · generation 0.00119625

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### characters-standalone-release-date

**Question** On what date will Chat Buddy Characters launch as a standalone application?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1729.99 · retrieval 342.15 · generation 1387.8231949638575
- Tokens · query input 13 · generation input 1073 · generation output 39
- Estimated cost (USD) · total 0.00098051 · query 0.00000026 · generation 0.00098025

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### celebrity-pretrained-held-out-accuracy

**Question** What held-out test accuracy did the ImageNet-pretrained classifier achieve in Celebrity Faces?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1422.52 · retrieval 424.63 · generation 997.8654169244692
- Tokens · query input 17 · generation input 871 · generation output 58
- Estimated cost (USD) · total 0.00091459 · query 0.00000034 · generation 0.00091425

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### diabetes-live-sagemaker-endpoint-url

**Question** What is the current public HTTPS URL of the deployed Diabetes Prediction SageMaker inference endpoint?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1921.90 · retrieval 451.92 · generation 1469.970004982315
- Tokens · query input 17 · generation input 1504 · generation output 60
- Estimated cost (USD) · total 0.00139834 · query 0.00000034 · generation 0.001398

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.
