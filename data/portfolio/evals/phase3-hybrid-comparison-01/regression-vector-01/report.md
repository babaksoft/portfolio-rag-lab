# Evaluation report

Index `a7dca16f6c66f2250d30c9a37dcd5e5c6f5df3beff6cbaa9b0fd07470b4b87b0` · 27 cases · 0 execution errors · Retrieval `vector` (top 5)

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 0.9782608695652174 | 23 |
| Citation validity | 1.0 | 22 |
| Outcome accuracy | 0.9629629629629629 | 27 |
| Faithfulness | 0.9773837273837274 | 22 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.04971395 (27/27 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "b28b90bbb3e314686b06b176a2809dacde28924f1346ba135bfff20c073d900d",
  "dataset_sha256": "5adf997d1e9c2fdb289d1c0704a8e83bb7f2316cd987382ba2209271dd2de2ff",
  "cases_sha256": "42fbb5c98c57d79eb4d76faa689690ab152a4974c8ba80bffb81d6209b11f89a",
  "cases": {}
}
```

## Cases

### chat-context-budget

**Question** When a general Chat conversation approaches the selected model's context limit, what stays in the prompt and what can be dropped?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9230769230769231
- Latency (ms) · total 8185.28 · retrieval 3876.29 · generation 4308.9252329664305
- Tokens · query input 24 · generation input 1056 · generation output 278
- Estimated cost (USD) · total 0.00204348 · query 0.00000048 · generation 0.002043

> As the prompt nears the model’s context limit, the current input stays in the prompt exactly once, along with the active conversation summary and the configured minimum number of recent uncovered complete turns when those are present. After that, Chat may include active memories in most-recently-updated order and then additional uncovered turns from newest to oldest, as long as they fit. &#91;1&#93;
>
> When the eligible context exceeds the trigger, Chat can compress the oldest uncovered complete turns into the prior summary, leaving the recent turns verbatim. Oversized optional items are skipped whole, and pending, failed, interrupted, or partial output never enters history context. &#91;1&#93; &#91;2&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Prompt capacity reserves space for the requested or default output and fixed prompt overhead.
2. **covered** — The current input appears once. An active summary and the configured minimum of recent uncovered complete turns are mandatory when present.
3. **covered** — Active memories are tried by most recent update, followed by extra uncovered turns newest first. Optional items that do not fit are skipped whole.
4. **not covered** — Incomplete output is excluded and the response provider is not called if mandatory context still cannot fit.

### chat-summary-and-memory

**Question** What is the difference between a rolling summary and an extracted memory in general Chat, and can either reach Characters?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3017.77 · retrieval 336.76 · generation 2680.9347870294005
- Tokens · query input 22 · generation input 1183 · generation output 277
- Estimated cost (USD) · total 0.00213419 · query 0.00000044 · generation 0.00213375

> In general Chat, a rolling summary is a compressed account of one conversation’s completed history, created by compressing the oldest uncovered complete turns when the context budget is getting tight. It is not a verbatim transcript and not a shared memory. &#91;2&#93;
>
> An extracted memory is a separately managed long-term memory created from the exact committed user/assistant pair. It has a stable ID, revision history, provenance, and can be corrected, excluded, reactivated, or purged independently of summaries. &#91;1&#93;
>
> They also serve different roles: rolling summaries are for compressing chat history within a conversation, while extracted memories are eligible across Chat conversations as active revisions, subject to prompt budget. &#91;1&#93; &#91;2&#93; &#91;4&#93;
>
> Neither rolling summaries nor Chat extracted memories can reach Characters. Characters never receives Chat memories or summaries, and the two areas are separated by distinct prompts, repositories, schemas, and migrations with no cross-area imports or queries. &#91;1&#93;

Required facts: 2/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The rolling summary compresses older completed turns within one conversation and records the newest assistant message covered.
2. **covered** — Extraction uses the exact committed user and assistant turn. Current active memory revisions are eligible across Chat conversations as the prompt budget allows.
3. **covered** — Characters receives neither general Chat summaries nor general Chat memories.

### chat-memory-lifecycle

**Question** What happens to extracted Chat memories when their source conversation is deleted, and how can a user remove a memory?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3039.22 · retrieval 313.68 · generation 2725.4861399997026
- Tokens · query input 22 · generation input 1177 · generation output 209
- Estimated cost (USD) · total 0.00182369 · query 0.00000044 · generation 0.00182325

> If the source conversation is deleted, extracted Chat memories are not deleted; they remain intact, and only the memory’s source is marked unavailable. &#91;1&#93;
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
- Latency (ms) · total 2296.84 · retrieval 979.00 · generation 1317.78092100285
- Tokens · query input 18 · generation input 1215 · generation output 215
- Estimated cost (USD) · total 0.00187911 · query 0.00000036 · generation 0.00187875

> Ongoing keeps one continuous, branchable conversation and uses a rolling summary, but it has no extracted long-term memory. &#91;1&#93; &#91;5&#93;
>
> Storyline treats history as a named sequence of scenes: users can retry, select alternatives, or branch in the latest scene, but branching from an older scene with later history requires a reviewed, independent fork. Storyline also has branch- and time-aware extracted memory. &#91;1&#93;
>
> Timeline creates a day only when interaction begins, using the captured local timezone. Only the latest open day can be retried or branched; closed days are readable but immutable and cannot be forked. Timeline uses only the current day's transcript as short-term history, while eligible memory and evolution carry across days. &#91;1&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — Ongoing is continuous and branchable, keeps a rolling summary, and has no extracted long-term memory.
2. **covered** — Storyline organizes a continuity into scenes. Branching from an older scene with later history requires a reviewed independent fork.
3. **covered** — Timeline creates days using the captured timezone as interaction begins. Closed days are readable, with retry and branching confined to the latest open day.
4. **covered** — Only the current day's transcript supplies Timeline short-term history. Eligible memory and evolution carry across days.

### characters-evolution-acceptance

**Question** How does an accepted relationship change in Characters go from a completed selected turn to durable state?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9166666666666666
- Latency (ms) · total 3310.89 · retrieval 299.61 · generation 3011.225082911551
- Tokens · query input 18 · generation input 1290 · generation output 373
- Estimated cost (USD) · total 0.00264636 · query 0.00000036 · generation 0.002646

> After the visible reply is committed, &#96;EvolutionEffectService.process&#96; checks that the persona reply directly follows its user message on the owning continuity’s selected path, reserves one idempotent effect, and selects a bounded snapshot. &#96;BaselineEvolutionStrategy.propose&#96; turns the provider output into typed commands and maps cited turns to exact turn references. &#91;2&#93;
>
> If validation succeeds, &#96;DbEvolutionRepository.complete&#96; commits the terminal effect in one transaction and, on acceptance, writes one immutable event per command plus both projection caches. The projections are then rebuilt by replaying accepted events from the reviewed relationship, and only selected evidence remains eligible; the caches are rebuildable and not the source of truth. &#91;2&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **covered** — The service verifies the completed turn on the selected path and reserves an idempotent effect for the persona checkpoint.
2. **not covered** — The strategy receives a bounded snapshot and proposes typed changes, each citing the new turn.
3. **not covered** — Application validation checks evidence and policy and rejects a failed proposal as a whole. A valid empty proposal records no change.
4. **covered** — Acceptance commits the terminal effect, an immutable event per command, and both projection caches in one transaction.

### characters-evolution-replay-and-correction

**Question** What happens to a Characters persona adaptation when I switch branches, and how can I inspect or correct it?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3035.36 · retrieval 334.24 · generation 2701.04465901386
- Tokens · query input 21 · generation input 1352 · generation output 336
- Estimated cost (USD) · total 0.00252642 · query 0.00000042 · generation 0.002526

> When you switch to a saved alternative branch, any evolution event that depends on the previously selected evidence can be deactivated, and switching back can restore that event’s eligibility. A fresh continuity does not inherit prior adaptations, while a reviewed Storyline fork only copies evolution supported by the copied history. &#91;3&#93;
>
> To inspect it, open the continuity page and expand Relationship evolution to compare the starting and current state, review milestones and active adaptations, and read the exact user/persona exchanges behind the inference. The inspection service also separates the selected evidence from the active interpretation and shows rejected effects for diagnostics. &#91;1&#93;
>
> To correct it on an active continuity, you can exclude, replace, or restore an interpretation. That appends a correction and rebuilds future context without editing the original event, transcript, or authored persona. Adaptations also do not rewrite the authored persona or store factual memories. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Replay starts from the reviewed starting relationship and no adaptations, using accepted events whose exact cited exchanges remain selected.
2. **covered** — Switching branches can deactivate an event and reselecting its evidence can restore eligibility.
3. **covered** — The Relationship evolution panel exposes active adaptations and the supporting user and persona exchanges.
4. **covered** — On an active continuity, excluding, replacing, or restoring an interpretation appends a correction and leaves the original event and transcript intact.

### diabetes-data-cleaning-and-splits

**Question** How did Diabetes Prediction clean the dataset, and which split was used for exploration, choosing thresholds, and reporting the final results?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2664.07 · retrieval 341.20 · generation 2322.811685036868
- Tokens · query input 25 · generation input 975 · generation output 222
- Estimated cost (USD) · total 0.00173075 · query 0.0000005 · generation 0.00173025

> The dataset was cleaned by removing 3,854 duplicate rows and then 182 rows with conflicting labels, reducing it from 100,000 to 95,964 records. The excerpt says the exact rule used to identify label conflicts was not specified. &#91;2&#93;
>
> Exploratory analysis was limited to the training split, which was 80% of the data. &#91;2&#93;
>
> The validation split, which was 10% of the data, was used to compare probability thresholds and select operating points. &#91;2&#93;
>
> The final results were reported on the held-out test split, which was 10% of the data. &#91;2&#93; &#91;5&#93;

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
- Latency (ms) · total 2140.33 · retrieval 340.35 · generation 1799.932830967009
- Tokens · query input 41 · generation input 1359 · generation output 258
- Estimated cost (USD) · total 0.00218107 · query 0.00000082 · generation 0.00218025

> For HistGradientBoosting, the triage cutoff selected on validation was 0.3631. Its acceptance criteria were recall at least 0.96 and precision at least 0.25. On the held-out test split at that cutoff, it achieved recall 0.9607, precision 0.4024, and F1 0.5672. &#91;3&#93;
>
> For HistGradientBoosting, the balanced cutoff selected on validation was 0.8871. Its acceptance criterion was F1 at least 0.68. On the held-out test split at that cutoff, it achieved recall 0.6663, precision 0.9756, and F1 0.7918. &#91;3&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — The triage policy required recall of at least 0.96 and precision of at least 0.25.
2. **covered** — The triage cutoff was 0.3631, with held-out recall 0.9607 and precision 0.4024.
3. **covered** — The balanced policy required F1 of at least 0.68.
4. **covered** — The balanced cutoff was 0.8871, with held-out F1 of 0.7918.

### diabetes-mode-switch-and-shap

**Question** In the local Diabetes Prediction app, what happens to the model, predicted probability, label, and SHAP explanation when I switch operating modes for the same input?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2132.92 · retrieval 330.89 · generation 1801.9604210276157
- Tokens · query input 32 · generation input 929 · generation output 223
- Estimated cost (USD) · total 0.00170089 · query 0.00000064 · generation 0.00170025

> Switching operating modes does not change the model itself: the app uses the same frozen HistGradientBoosting model artifact, and the mode only changes the decision threshold (triage uses 0.3631 and balanced uses 0.8871). &#91;1&#93; &#91;3&#93;
>
> For the same input, the predicted probability stays the same and the SHAP explanation stays the same across modes, because the threshold is applied after scoring. &#91;1&#93;
>
> What can change when you switch modes is the predicted label, since the label is determined by the selected threshold. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — Both modes use the same frozen HistGradientBoosting artifact.
2. **covered** — The selected mode changes the threshold, which can change the binary label for the same input.
3. **covered** — The predicted probability stays the same.
4. **not covered** — The SHAP explanation stays the same because it explains the probability in the transformed feature space.

### diabetes-sagemaker-threshold-artifact

**Question** How does thresholds.json get from SageMaker training into evaluation and inference, and do the two scripts agree when the positive-class probability exactly equals the cutoff?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2620.84 · retrieval 311.44 · generation 2309.357332997024
- Tokens · query input 30 · generation input 1540 · generation output 250
- Estimated cost (USD) · total 0.0022806 · query 0.0000006 · generation 0.00228

> During SageMaker training, the entry point writes thresholds.json into the model directory alongside model.joblib and metadata.json. The evaluation job then reads a model archive from the configured S3 path models/model.tar.gz and loads the pipeline, metadata, and thresholds from that archive. The inference endpoint uses the same archive path and loads model.joblib and thresholds.json together, then chooses the cutoff based on the first row’s mode before scoring the batch. &#91;1&#93;
>
> The two scripts do not agree on the exact cutoff. Inference treats a positive-class probability equal to the threshold as positive by using &#62;=, while evaluation does not count equality as positive and uses &#62;. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — sm&#95;train.py writes the fixed triage and balanced thresholds to thresholds.json alongside the model artifacts.
2. **covered** — sm&#95;evaluate.py reads the thresholds from the model archive.
3. **covered** — sm&#95;inference.py loads thresholds.json with the model and chooses the cutoff using the first row's mode for the batch.
4. **covered** — Inference treats equality as positive using &#62;=, while evaluation uses &#62;.

### celebrity-scratch-cnn-and-optimizer

**Question** How did the first Celebrity Faces scratch CNN behave, and what did the comparison of Adam, RMSprop, and momentum SGD show?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9166666666666666
- Latency (ms) · total 1987.93 · retrieval 339.54 · generation 1648.3251169556752
- Tokens · query input 26 · generation input 996 · generation output 263
- Estimated cost (USD) · total 0.00193102 · query 0.00000052 · generation 0.0019305

> The first scratch Celebrity Faces CNN did learn, as both training and validation loss decreased, but it converged slowly and its validation accuracy fluctuated, so its generalization was unstable and performance stayed below deployment needs. &#91;1&#93;
>
> In the optimizer comparison on the deeper CNN, Adam was the fastest and smoothest to converge and achieved the best validation accuracy; RMSprop behaved similarly but with noisier validation results; and momentum SGD learned much more slowly, needed more epochs, and produced lower validation performance. &#91;1&#93;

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
- Latency (ms) · total 2391.74 · retrieval 295.76 · generation 2095.9025969495997
- Tokens · query input 26 · generation input 846 · generation output 135
- Estimated cost (USD) · total 0.00124252 · query 0.00000052 · generation 0.001242

> On its own, dropout reduced overfitting and narrowed the training–validation gap, without a separate reported effect on training difficulty. &#91;1&#93;
>
> On its own, stronger augmentation made training harder, delayed overfitting, and improved robustness. &#91;1&#93;
>
> When dropout and stronger augmentation were combined, they gave the best reported balance between learning and generalization, though the model still struggled to learn useful visual features from the dataset. &#91;1&#93;

Required facts: 3/3 judged facts covered · 3/3 reviewed.

1. **covered** — Dropout alone reduced overfitting and narrowed the training–validation gap.
2. **covered** — Stronger augmentation alone made training harder, delayed overfitting, and improved robustness.
3. **covered** — The combination gave the best reported balance between learning and generalization, while feature learning remained limited.

### celebrity-framework-and-transfer-learning

**Question** What did the PyTorch Lightning port show about framework choice, and what experiment did Celebrity Faces propose next?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2085.67 · retrieval 299.73 · generation 1785.8831419143826
- Tokens · query input 22 · generation input 878 · generation output 163
- Estimated cost (USD) · total 0.00139244 · query 0.00000044 · generation 0.001392

> The PyTorch Lightning port showed that TensorFlow and PyTorch reached similar learning curves and comparable performance, so framework choice was probably not the bottleneck; the bigger issue seemed to be limited feature learning from the small, varied dataset. &#91;1&#93; &#91;3&#93;
>
> Celebrity Faces proposed next to test transfer learning by using an ImageNet-pretrained backbone as a feature extractor and training a 10-class classifier on top, then comparing validation performance with the scratch baseline. &#91;4&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Experiment 4 ported the best TensorFlow scratch configuration to PyTorch with PyTorch Lightning, retaining dropout and stronger augmentation.
2. **covered** — The two implementations had similar learning curves and comparable performance.
3. **covered** — The reported pattern pointed to limited feature learning with the small dataset rather than framework choice.
4. **covered** — The proposed next experiment uses ImageNet-pretrained features for 10-class classification and compares validation performance with the scratch baseline.

### support-desk-boardlight-account-scope

**Question** Can a Support Desk operator use the implemented Boardlight workflow to verify that a customer's Pro subscription is active?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1979.17 · retrieval 304.64 · generation 1674.4867980014533
- Tokens · query input 22 · generation input 1124 · generation output 162
- Estimated cost (USD) · total 0.00157244 · query 0.00000044 · generation 0.001572

> No. The implemented Boardlight workflow can explain general account checks, but it cannot verify a customer's payment, subscription, or membership status, so it cannot be used to verify that a Pro subscription is active. &#91;1&#93; &#91;2&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The current operator workflow answers general Boardlight product questions with an unreviewed draft and versioned evidence, or an evidence gap.
2. **covered** — It cannot verify an individual customer's subscription, payment, or membership status.
3. **not covered** — Authorized account investigation and case workflows are planned.

### support-desk-lookup-and-abstention

**Question** What limits apply to lookup&#95;references, what can its citation checks establish, and what does a Boardlight operator get when the references are insufficient?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8888888888888888
- Latency (ms) · total 3466.85 · retrieval 320.92 · generation 3145.8786849398166
- Tokens · query input 28 · generation input 1373 · generation output 431
- Estimated cost (USD) · total 0.00296981 · query 0.00000056 · generation 0.00296925

> &#96;lookup&#95;references&#96; allows up to two lookups per generation, with up to four sources per lookup. &#91;2&#93;
>
> Its citation checks can establish whether the citation marker and excerpt identity match the sent context, and whether a citation to a retrieved-but-unsent excerpt is invalid; they do not establish that the source actually supports the claim. &#91;3&#93; &#91;1&#93;
>
> When the references are insufficient, a Boardlight operator gets an unreviewed draft that explains the evidence gap, gives a concrete next step, and returns an empty evidence list. &#91;2&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — lookup&#95;references supplies packaged, versioned Boardlight v1 documentation.
2. **covered** — Each generation allows up to two lookups with up to four sources per lookup.
3. **covered** — The application checks citation references, and a passing check alone does not establish claim support.
4. **covered** — The current evidence-gap response explains the gap, gives a concrete next step, and returns an empty evidence list.

### support-desk-idempotency-and-linked-retry

**Question** When resending a Boardlight question, how does Support Desk distinguish reopening a saved draft, resubmitting the same UUID, and explicitly retrying a failed attempt?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2573.33 · retrieval 465.25 · generation 2108.0185601022094
- Tokens · query input 34 · generation input 1325 · generation output 243
- Estimated cost (USD) · total 0.00208793 · query 0.00000068 · generation 0.00208725

> Reopening a saved draft is an operator-scoped action in Streamlit/Saved drafts: the authenticated operator can page through and reopen only their own saved questions, drafts, and evidence, and this happens without another model call. &#91;2&#93; &#91;4&#93;
>
> Resubmitting the same UUID is treated as an exact idempotent repeat: the client submission UUID is the idempotency key, and an exact repeat of the authenticated submission replays the stored terminal outcome without calling the model again. &#91;1&#93;
>
> Explicitly retrying a failed attempt means creating a new submission UUID, naming the failed, timed-out, or cancelled attempt, and keeping the retry under the original interaction; each attempt can have only one direct retry. &#91;1&#93;

Required facts: 4/5 judged facts covered · 5/5 reviewed.

1. **covered** — An operator can reopen only their own saved drafts without another model call.
2. **covered** — An exact repeat of an authenticated submission UUID replays the stored terminal outcome without another model call.
3. **not covered** — Reusing the UUID with different input is rejected.
4. **covered** — An explicit retry uses a new UUID, names the prior failed attempt, and stays under the original interaction.
5. **covered** — Each attempt can have only one direct retry.

### support-desk-boardlight-judge-disagreements

**Question** What did the Boardlight evaluation find that passing structural checks and a perfect Faithfulness score could still miss?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2379.51 · retrieval 324.65 · generation 2054.816924035549
- Tokens · query input 21 · generation input 1408 · generation output 228
- Estimated cost (USD) · total 0.00208242 · query 0.00000042 · generation 0.002082

> The evaluation found that passing structural checks and even scoring 1.00 on Faithfulness could still miss instruction-handling and claim-support problems. For example, one draft passed every structural check while making a false claim about the board limit, and another scored 1.00 despite failing to clarify which link instructions applied or implying something the human review rejected. &#91;1&#93; &#91;4&#93;

Required facts: 0/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The Q11 fixture passed the structural checks while claiming 90 boards from BL-PLANS, which says the limit is three.
2. **not covered** — The Q10 draft gave both sets of link instructions instead of first clarifying which applied, despite scoring 1.00 in both paid runs.
3. **not covered** — In the repeat run, human review rejected Q01's implication that a Free workspace could have six members despite a 1.00 Faithfulness score.

### lab-current-answer-path-and-agentic-plan

**Question** What does Portfolio Retrieval Lab currently do when a reviewer submits a question, and where do multi-turn chat and agentic retrieval fit in its roadmap?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2459.98 · retrieval 360.78 · generation 2099.1559580434114
- Tokens · query input 30 · generation input 1007 · generation output 231
- Estimated cost (USD) · total 0.00179535 · query 0.0000006 · generation 0.00179475

> When a reviewer submits a question, Streamlit sends it to FastAPI through a typed client. FastAPI resolves the active reviewed index, ranks excerpts by exact cosine similarity with deterministic tie-breaking, sends up to five excerpts to generation, and returns either a cited answer or an abstention if the evidence is insufficient. Reviewers can expand citations in Streamlit to inspect the retrieved Markdown, corpus version, and line range. &#91;1&#93;
>
> Multi-turn chat and agentic retrieval are not implemented yet in the current Slice 2 system. In the roadmap, Phase 4 adds deterministic multi-turn chat first, then compares it with a read-only retrieval agent that can decompose questions or retry within strict limits. Phase 5 then uses measured quality, latency, cost, and reliability to route requests to the least complex adequate path. &#91;2&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — Streamlit sends the question to FastAPI through a typed client.
2. **not covered** — FastAPI searches the active PostgreSQL/pgvector build using exact cosine ranking and sends up to five excerpts to generation.
3. **covered** — The current assistant is single-turn and returns a cited answer or abstains when evidence is insufficient.
4. **covered** — Phase 4 plans deterministic multi-turn chat before comparing it with a bounded read-only retrieval agent.

### lab-index-activation-and-rollback

**Question** In Portfolio Retrieval Lab, what identifies an index build, and how can someone check, activate, or roll back a build without losing the previous one?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8571428571428571
- Latency (ms) · total 2976.18 · retrieval 438.11 · generation 2538.02232502494
- Tokens · query input 31 · generation input 1214 · generation output 217
- Estimated cost (USD) · total 0.00188762 · query 0.00000062 · generation 0.001887

> An index build is identified by a build ID that hashes the corpus version, the chunking revision, the embedding model, and the embedding dimensions. &#91;1&#93;
>
> Someone can check a candidate build by its ID against the pinned evaluation cases before explicitly activating it. &#91;1&#93;
>
> A failed build does not replace the active index, so the active pointer stays unchanged, and rolling back means reactivating a prior build rather than losing it. &#91;1&#93;

Required facts: 3/5 judged facts covered · 5/5 reviewed.

1. **covered** — The build ID hashes the corpus version, chunking revision, embedding model, and embedding dimensions.
2. **not covered** — An existing build ID skips re-embedding.
3. **not covered** — A new build publishes metadata and chunks atomically, and a failed build leaves the active pointer unchanged.
4. **covered** — A candidate can be queried or benchmarked by ID before explicit activation.
5. **covered** — Rollback reactivates a prior build.

### lab-evaluation-retrieval-versus-generation

**Question** When the Lab's Phase 3 vector rerun covered more required facts than Phase 2, what changed, and how does the benchmark distinguish a retrieval miss from an answer omission?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2431.15 · retrieval 295.91 · generation 2135.1651939330623
- Tokens · query input 36 · generation input 1449 · generation output 194
- Estimated cost (USD) · total 0.00196047 · query 0.00000072 · generation 0.00195975

> The change was not a retrieval change: the clean Phase 3 vector rerun used the same ranked evidence ranges and sent excerpts as Phase 2, but required-fact coverage increased from 29/42 to 34/42. The excerpts say this shows answer quality can improve without any retrieval change. &#91;1&#93; &#91;2&#93; &#91;3&#93;
>
> The benchmark distinguishes a retrieval miss from an answer omission by separating retrieval coverage from what is actually passed to generation. Recall@5 measures whether the retrieved hits cover the expected line ranges, sent-evidence coverage measures the excerpts sent to the model, and required-fact review judges completeness against the saved answer. In the Phase 3 rerun, the remaining missing or partial facts were supported in the sent excerpts, so they were generation omissions rather than retrieval or context-cutoff misses. &#91;2&#93; &#91;4&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **covered** — Required-fact coverage rose from 29/42 to 34/42 with the same ranked evidence and sent excerpts.
2. **not covered** — Recall@5 measures coverage in the first five hits, while sent-evidence coverage measures the excerpts actually sent to generation.
3. **not covered** — The eight facts still missing or partial all had support in the sent excerpts, so they were generation omissions.

### compare-google-sign-in-and-group-authorization

**Question** After Google/Cognito sign-in, which component owns browser authentication in Support Desk and Portfolio Retrieval Lab, what credentials reach FastAPI, and which group does each API require?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 4193.43 · retrieval 349.95 · generation 3843.422793899663
- Tokens · query input 35 · generation input 1357 · generation output 448
- Estimated cost (USD) · total 0.00303445 · query 0.0000007 · generation 0.00303375

> In Support Desk, the public ALB owns browser sign-in and session refresh, and Streamlit forwards the ALB identity headers x-amzn-oidc-data and x-amzn-oidc-accesstoken to FastAPI. FastAPI requires membership in the reviewers group. &#91;2&#93; &#91;4&#93;
>
> In Portfolio Retrieval Lab, Streamlit owns the OIDC authorization-code flow and application session, receives the Cognito redirect at /oauth2callback, and forwards only the Cognito access token to task-local FastAPI. FastAPI requires membership in the operators group. &#91;1&#93;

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
- Latency (ms) · total 2289.95 · retrieval 469.79 · generation 1820.0959989335388
- Tokens · query input 27 · generation input 858 · generation output 174
- Estimated cost (USD) · total 0.00142704 · query 0.00000054 · generation 0.0014265

> When the reference lookup failed in Support Desk, the tool span recorded &#96;lookup&#95;failed&#96; and the request returned HTTP 502. &#91;2&#93;
>
> When generation timed out in Portfolio Retrieval Lab, the smoke check returned HTTP 504. &#91;1&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Support Desk links the POST /questions request, agent run, and reference lookup tool spans.
2. **covered** — The rejected lookup recorded lookup&#95;failed on the tool span and returned HTTP 502.
3. **not covered** — The Lab links UI and API activity across retrieval and generation, with a trace ID in the API request&#95;completed log.
4. **not covered** — The Lab's forced generation timeout returned HTTP 504, appeared in a five-span trace, and incremented the provider timeout metric.

### compare-dvc-and-mlflow-use

**Question** Both Diabetes Prediction and Celebrity Faces use DVC and MLflow. What data does each project version, and what does each record or publish through MLflow?

- Expected answered. Observed abstained (`model_abstained`).
- Recall 0.5 · citations — · outcome match fail · Faithfulness `abstained`
- Latency (ms) · total 1637.14 · retrieval 331.02 · generation 1306.1041089240462
- Tokens · query input 31 · generation input 831 · generation output 136
- Estimated cost (USD) · total 0.00123587 · query 0.00000062 · generation 0.00123525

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
- Latency (ms) · total 1523.50 · retrieval 485.86 · generation 1037.6245810184628
- Tokens · query input 16 · generation input 1007 · generation output 46
- Estimated cost (USD) · total 0.00096257 · query 0.00000032 · generation 0.00096225

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### characters-standalone-release-date

**Question** On what date will Chat Buddy Characters launch as a standalone application?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1475.85 · retrieval 296.00 · generation 1179.8395899822935
- Tokens · query input 13 · generation input 1090 · generation output 46
- Estimated cost (USD) · total 0.00102476 · query 0.00000026 · generation 0.0010245

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### celebrity-pretrained-held-out-accuracy

**Question** What held-out test accuracy did the ImageNet-pretrained classifier achieve in Celebrity Faces?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1648.06 · retrieval 347.37 · generation 1300.6763990269974
- Tokens · query input 17 · generation input 871 · generation output 67
- Estimated cost (USD) · total 0.00095509 · query 0.00000034 · generation 0.00095475

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### diabetes-live-sagemaker-endpoint-url

**Question** What is the current public HTTPS URL of the deployed Diabetes Prediction SageMaker inference endpoint?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1520.35 · retrieval 452.86 · generation 1067.4773569917306
- Tokens · query input 17 · generation input 1331 · generation output 46
- Estimated cost (USD) · total 0.00120559 · query 0.00000034 · generation 0.00120525

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.
