# Evaluation report

Index `a7dca16f6c66f2250d30c9a37dcd5e5c6f5df3beff6cbaa9b0fd07470b4b87b0` · 27 cases · 0 execution errors · Retrieval `vector` (top 5)

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 0.9782608695652174 | 23 |
| Citation validity | 1.0 | 22 |
| Outcome accuracy | 0.9629629629629629 | 27 |
| Faithfulness | 0.981268439163176 | 22 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.05055545 (27/27 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "c411378690dc68c1c4166bc37604833fba30fa634edda49a6934d84a53f48623",
  "dataset_sha256": "5adf997d1e9c2fdb289d1c0704a8e83bb7f2316cd987382ba2209271dd2de2ff",
  "cases_sha256": "783844bf65ac3a0ca267b586370d54752f555c81f95dd67ea910e3036876f4f8",
  "cases": {}
}
```

## Cases

### chat-context-budget

**Question** When a general Chat conversation approaches the selected model's context limit, what stays in the prompt and what can be dropped?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9285714285714286
- Latency (ms) · total 5980.50 · retrieval 3552.36 · generation 2428.0483360635117
- Tokens · query input 24 · generation input 1056 · generation output 211
- Estimated cost (USD) · total 0.00174198 · query 0.00000048 · generation 0.0017415

> As the prompt approaches the context limit, the current input stays in the prompt exactly once, along with the active conversation summary and the configured minimum number of recent uncovered complete turns when those are present. Active memories are also tried in most-recently-updated order, followed by additional uncovered turns newest first, as long as they fit within the prompt budget. &#91;1&#93;
>
> What can be dropped are oversized optional items, which are skipped whole. Older uncovered complete turns can be compressed into the prior summary, leaving only the recent turns verbatim. Pending, failed, interrupted, and partial output never enter the history context at all. &#91;1&#93; &#91;2&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Prompt capacity reserves space for the requested or default output and fixed prompt overhead.
2. **covered** — The current input appears once. An active summary and the configured minimum of recent uncovered complete turns are mandatory when present.
3. **covered** — Active memories are tried by most recent update, followed by extra uncovered turns newest first. Optional items that do not fit are skipped whole.
4. **not covered** — Incomplete output is excluded and the response provider is not called if mandatory context still cannot fit.

### chat-summary-and-memory

**Question** What is the difference between a rolling summary and an extracted memory in general Chat, and can either reach Characters?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9230769230769231
- Latency (ms) · total 4550.92 · retrieval 384.04 · generation 4166.789737995714
- Tokens · query input 22 · generation input 1183 · generation output 220
- Estimated cost (USD) · total 0.00187769 · query 0.00000044 · generation 0.00187725

> A rolling summary is a compressed account of one conversation’s completed history, created by compacting the oldest uncovered complete turns when the chat context gets too full. It is not a verbatim transcript and it is tied to that conversation’s summary checkpoint and predecessor versions. &#91;2&#93;
>
> An extracted memory is created from an exact committed user/assistant pair, not from summaries or partial turns. It is a separate long-term memory item with a stable ID, current revision, and provenance, and only current active revisions are eligible across Chat conversations. &#91;1&#93;
>
> Characters cannot receive Chat memories or summaries. The two areas are separate, with no cross-area imports or queries, so neither rolling summaries nor extracted Chat memories reach Characters. &#91;1&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The rolling summary compresses older completed turns within one conversation and records the newest assistant message covered.
2. **not covered** — Extraction uses the exact committed user and assistant turn. Current active memory revisions are eligible across Chat conversations as the prompt budget allows.
3. **covered** — Characters receives neither general Chat summaries nor general Chat memories.

### chat-memory-lifecycle

**Question** What happens to extracted Chat memories when their source conversation is deleted, and how can a user remove a memory?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3102.92 · retrieval 965.62 · generation 2137.202917947434
- Tokens · query input 22 · generation input 1177 · generation output 198
- Estimated cost (USD) · total 0.00177419 · query 0.00000044 · generation 0.00177375

> If the source conversation is deleted, its summaries are removed, but extracted memories remain intact and their source is marked unavailable. &#91;1&#93;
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
- Latency (ms) · total 2321.53 · retrieval 427.55 · generation 1893.8798130257055
- Tokens · query input 18 · generation input 1215 · generation output 335
- Estimated cost (USD) · total 0.00241911 · query 0.00000036 · generation 0.00241875

> Ongoing keeps history as one continuous, branchable conversation with a rolling summary, and it does not use extracted long-term memory. &#91;1&#93;
>
> Storyline handles history as a named sequence of scenes: users can retry, choose alternatives, or branch from the latest scene, but branching from an older scene that has later history requires a reviewed, independent fork. Storyline also uses branch-aware extracted memory. &#91;1&#93;
>
> Timeline organizes history by day. A day is created when interaction begins in the local timezone, only the latest open day can be retried or branched, and closed days remain readable but immutable and cannot be forked. Timeline uses only the current day's transcript as short-term history, while eligible memory and evolution carry across days. &#91;1&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — Ongoing is continuous and branchable, keeps a rolling summary, and has no extracted long-term memory.
2. **covered** — Storyline organizes a continuity into scenes. Branching from an older scene with later history requires a reviewed independent fork.
3. **covered** — Timeline creates days using the captured timezone as interaction begins. Closed days are readable, with retry and branching confined to the latest open day.
4. **covered** — Only the current day's transcript supplies Timeline short-term history. Eligible memory and evolution carry across days.

### characters-evolution-acceptance

**Question** How does an accepted relationship change in Characters go from a completed selected turn to durable state?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3496.26 · retrieval 429.45 · generation 3066.728300997056
- Tokens · query input 18 · generation input 1290 · generation output 292
- Estimated cost (USD) · total 0.00228186 · query 0.00000036 · generation 0.0022815

> After the visible reply is committed, the evolution service verifies that the persona reply directly follows its user message on the owning continuity’s selected path, reserves one idempotent effect for the checkpoint, and selects a bounded snapshot. &#91;2&#93;
>
> The proposal is then validated for provenance, scope, revisions, evidence eligibility, and relationship-specific constraints; if it is accepted, the repository commits the terminal effect and writes one immutable event per command in a single transaction. &#91;2&#93;
>
> That accepted event stores the typed change, rationale, exact evidence references, revisions, timestamp, and configuration provenance, and the projection service later replays the accepted events from the reviewed relationship to rebuild the durable projections. &#91;2&#93;
>
> The projections are rebuildable caches, not the source of truth, so durability comes from the committed immutable events rather than from the replayed caches themselves. &#91;2&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **covered** — The service verifies the completed turn on the selected path and reserves an idempotent effect for the persona checkpoint.
2. **not covered** — The strategy receives a bounded snapshot and proposes typed changes, each citing the new turn.
3. **not covered** — Application validation checks evidence and policy and rejects a failed proposal as a whole. A valid empty proposal records no change.
4. **not covered** — Acceptance commits the terminal effect, an immutable event per command, and both projection caches in one transaction.

### characters-evolution-replay-and-correction

**Question** What happens to a Characters persona adaptation when I switch branches, and how can I inspect or correct it?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9473684210526315
- Latency (ms) · total 3134.53 · retrieval 411.87 · generation 2722.6063780253753
- Tokens · query input 21 · generation input 1352 · generation output 357
- Estimated cost (USD) · total 0.00262092 · query 0.00000042 · generation 0.0026205

> When you switch branches, a persona adaptation is replayed from the selected evidence, so changing to a saved alternative can deactivate the adaptation’s event, and switching back can make it eligible again. The projections are rebuildable caches, not the source of truth. &#91;3&#93;
>
> To inspect it, open the continuity page and expand Relationship evolution to compare the starting and current state, inspect milestones and active adaptations, and read the exact user/persona exchanges behind the inference. The inspection service also distinguishes selected evidence from the active interpretation and shows rejected effects for diagnostics. &#91;1&#93;
>
> To correct it on an active continuity, you can exclude, replace, or restore the interpretation. That appends a correction and rebuilds future context without editing the original event, transcript, or authored persona. &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Replay starts from the reviewed starting relationship and no adaptations, using accepted events whose exact cited exchanges remain selected.
2. **covered** — Switching branches can deactivate an event and reselecting its evidence can restore eligibility.
3. **covered** — The Relationship evolution panel exposes active adaptations and the supporting user and persona exchanges.
4. **covered** — On an active continuity, excluding, replacing, or restoring an interpretation appends a correction and leaves the original event and transcript intact.

### diabetes-data-cleaning-and-splits

**Question** How did Diabetes Prediction clean the dataset, and which split was used for exploration, choosing thresholds, and reporting the final results?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2565.40 · retrieval 323.26 · generation 2242.050559958443
- Tokens · query input 25 · generation input 975 · generation output 204
- Estimated cost (USD) · total 0.00164975 · query 0.0000005 · generation 0.00164925

> Diabetes Prediction cleaned the dataset by removing 3,854 duplicate rows and then 182 rows with conflicting labels, reducing the data from 100,000 to 95,964 rows before splitting. The exact rule for identifying label conflicts was not specified. &#91;2&#93;
>
> It used an 80/10/10 train/validation/test split. The training split was used for exploration and model fitting, the validation split was used to compare probability thresholds and select operating points, and the held-out test split was used to report the final results. &#91;2&#93; &#91;5&#93;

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
- Latency (ms) · total 2682.72 · retrieval 432.39 · generation 2250.271535012871
- Tokens · query input 41 · generation input 1359 · generation output 298
- Estimated cost (USD) · total 0.00236107 · query 0.00000082 · generation 0.00236025

> For the HistGradientBoosting model, Diabetes Prediction selected a cutoff of 0.3631 for triage and 0.8871 for balanced mode. The triage policy had to meet recall at least 0.96 and precision at least 0.25, while the balanced policy had to meet F1 at least 0.68. &#91;3&#93; &#91;5&#93;
>
> On the held-out test split, the triage policy at threshold 0.3631 achieved recall 0.9607, precision 0.4024, and F1 0.5672. The balanced policy at threshold 0.8871 achieved recall 0.6663, precision 0.9756, and F1 0.7918. Both met their respective criteria on the test set. &#91;3&#93;

Required facts: 4/4 judged facts covered · 4/4 reviewed.

1. **covered** — The triage policy required recall of at least 0.96 and precision of at least 0.25.
2. **covered** — The triage cutoff was 0.3631, with held-out recall 0.9607 and precision 0.4024.
3. **covered** — The balanced policy required F1 of at least 0.68.
4. **covered** — The balanced cutoff was 0.8871, with held-out F1 of 0.7918.

### diabetes-mode-switch-and-shap

**Question** In the local Diabetes Prediction app, what happens to the model, predicted probability, label, and SHAP explanation when I switch operating modes for the same input?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2336.99 · retrieval 308.98 · generation 2027.8850169852376
- Tokens · query input 32 · generation input 929 · generation output 197
- Estimated cost (USD) · total 0.00158389 · query 0.00000064 · generation 0.00158325

> For the same input, switching between operating modes does not change the model, the predicted probability, or the SHAP explanation. The app uses the same frozen HistGradientBoosting model and applies a different threshold after scoring: triage uses 0.3631 and balanced uses 0.8871. Because the threshold is applied after scoring, the predicted label can change when you switch modes, but the probability and SHAP explanation stay the same. &#91;1&#93; &#91;3&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — Both modes use the same frozen HistGradientBoosting artifact.
2. **covered** — The selected mode changes the threshold, which can change the binary label for the same input.
3. **covered** — The predicted probability stays the same.
4. **not covered** — The SHAP explanation stays the same because it explains the probability in the transformed feature space.

### diabetes-sagemaker-threshold-artifact

**Question** How does thresholds.json get from SageMaker training into evaluation and inference, and do the two scripts agree when the positive-class probability exactly equals the cutoff?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2888.27 · retrieval 299.12 · generation 2589.0982209239155
- Tokens · query input 30 · generation input 1540 · generation output 318
- Estimated cost (USD) · total 0.0025866 · query 0.0000006 · generation 0.002586

> During training, the entry point writes thresholds.json into the model directory alongside model.joblib and metadata.json. The evaluation job then reads the model archive from the configured S3 path models/model.tar.gz and loads the pipeline, metadata, and thresholds from that archive. The inference endpoint uses the same archive path and loads model.joblib and thresholds.json together from it. &#91;1&#93;
>
> The supplied sources do not show the training artifact being copied to the fixed S3 path used by evaluation and deployment, so they establish the intended configuration and file-handling behavior, but not the actual cloud transfer step. &#91;1&#93;
>
> The two scripts do not agree at an exact cutoff: inference predicts positive when the positive-class probability is greater than or equal to the threshold, while evaluation uses a strict greater-than comparison and therefore does not treat equality as positive. &#91;1&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — sm&#95;train.py writes the fixed triage and balanced thresholds to thresholds.json alongside the model artifacts.
2. **covered** — sm&#95;evaluate.py reads the thresholds from the model archive.
3. **not covered** — sm&#95;inference.py loads thresholds.json with the model and chooses the cutoff using the first row's mode for the batch.
4. **covered** — Inference treats equality as positive using &#62;=, while evaluation uses &#62;.

### celebrity-scratch-cnn-and-optimizer

**Question** How did the first Celebrity Faces scratch CNN behave, and what did the comparison of Adam, RMSprop, and momentum SGD show?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 1935.41 · retrieval 522.71 · generation 1412.59949200321
- Tokens · query input 26 · generation input 996 · generation output 184
- Estimated cost (USD) · total 0.00157552 · query 0.00000052 · generation 0.001575

> The first Celebrity Faces scratch CNN learned slowly: with image augmentation and Adam, both training and validation loss went down, but training converged slowly, validation accuracy fluctuated, and overall performance stayed below deployment needs. &#91;1&#93;
>
> In the optimizer comparison on a deeper CNN, Adam learned fastest, converged most smoothly, and reached the highest validation accuracy; RMSprop had similar convergence but noisier validation behavior; and momentum SGD learned much more slowly, needed more epochs, and had lower validation performance. &#91;1&#93;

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
- Latency (ms) · total 2439.30 · retrieval 445.09 · generation 1994.0860079368576
- Tokens · query input 26 · generation input 846 · generation output 116
- Estimated cost (USD) · total 0.00115702 · query 0.00000052 · generation 0.0011565

> Dropout alone reduced overfitting and narrowed the training–validation gap. &#91;1&#93;
>
> Stronger augmentation alone made training harder, delayed overfitting, and improved robustness. &#91;1&#93;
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
- Latency (ms) · total 2296.63 · retrieval 334.41 · generation 1962.0990230469033
- Tokens · query input 22 · generation input 878 · generation output 140
- Estimated cost (USD) · total 0.00128894 · query 0.00000044 · generation 0.0012885

> The PyTorch Lightning port showed that framework choice was not the bottleneck: the TensorFlow and PyTorch runs had similar learning curves and comparable performance, pointing instead to limited feature learning from the small, varied dataset. &#91;1&#93; &#91;3&#93;
>
> Celebrity Faces next proposed transfer learning: testing an ImageNet-pretrained backbone as a feature extractor and training a 10-class classifier on top, then comparing validation performance with the scratch baseline. &#91;4&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Experiment 4 ported the best TensorFlow scratch configuration to PyTorch with PyTorch Lightning, retaining dropout and stronger augmentation.
2. **covered** — The two implementations had similar learning curves and comparable performance.
3. **covered** — The reported pattern pointed to limited feature learning with the small dataset rather than framework choice.
4. **covered** — The proposed next experiment uses ImageNet-pretrained features for 10-class classification and compares validation performance with the scratch baseline.

### support-desk-boardlight-account-scope

**Question** Can a Support Desk operator use the implemented Boardlight workflow to verify that a customer's Pro subscription is active?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2323.69 · retrieval 312.20 · generation 2011.4309509517625
- Tokens · query input 22 · generation input 1124 · generation output 168
- Estimated cost (USD) · total 0.00159944 · query 0.00000044 · generation 0.001599

> No. The implemented Boardlight Support Desk workflow can explain general account checks, but it cannot verify a customer's payment, subscription, or membership status, so it cannot be used to verify that a Pro subscription is active. &#91;1&#93; &#91;2&#93;

Required facts: 1/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The current operator workflow answers general Boardlight product questions with an unreviewed draft and versioned evidence, or an evidence gap.
2. **covered** — It cannot verify an individual customer's subscription, payment, or membership status.
3. **not covered** — Authorized account investigation and case workflows are planned.

### support-desk-lookup-and-abstention

**Question** What limits apply to lookup&#95;references, what can its citation checks establish, and what does a Boardlight operator get when the references are insufficient?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2683.16 · retrieval 444.51 · generation 2238.5368769755587
- Tokens · query input 28 · generation input 1373 · generation output 207
- Estimated cost (USD) · total 0.00196181 · query 0.00000056 · generation 0.00196125

> &#96;lookup&#95;references&#96; lets each generation do at most two lookups, with up to four sources per lookup. &#91;2&#93;
>
> Citation checks can verify marker and excerpt identity against the sent context, but they cannot prove that a cited source actually supports the claim; a citation to a retrieved-but-unsent excerpt is invalid, and support is checked separately by claim review. &#91;3&#93; &#91;1&#93;
>
> When references are insufficient, a Boardlight operator gets an explicit evidence gap response that explains the gap, gives a concrete next step, and returns an empty evidence list. &#91;2&#93; &#91;1&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — lookup&#95;references supplies packaged, versioned Boardlight v1 documentation.
2. **covered** — Each generation allows up to two lookups with up to four sources per lookup.
3. **covered** — The application checks citation references, and a passing check alone does not establish claim support.
4. **covered** — The current evidence-gap response explains the gap, gives a concrete next step, and returns an empty evidence list.

### support-desk-idempotency-and-linked-retry

**Question** When resending a Boardlight question, how does Support Desk distinguish reopening a saved draft, resubmitting the same UUID, and explicitly retrying a failed attempt?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2675.94 · retrieval 391.07 · generation 2284.814225975424
- Tokens · query input 34 · generation input 1325 · generation output 241
- Estimated cost (USD) · total 0.00207893 · query 0.00000068 · generation 0.00207825

> Support Desk distinguishes a saved-draft reopen from a resubmission and a retry in three different ways: reopening a saved draft is just the authenticated operator paging through their own saved questions, drafts, and evidence in Saved drafts, with no new model call; resubmitting the same client submission UUID is an exact repeat that replays the stored terminal outcome without calling the model again; and explicitly retrying a failed attempt uses a new submission UUID that names the failed, timed-out, or cancelled attempt and stays under the original interaction. &#91;1&#93; &#91;2&#93; &#91;4&#93;

Required facts: 3/5 judged facts covered · 5/5 reviewed.

1. **covered** — An operator can reopen only their own saved drafts without another model call.
2. **covered** — An exact repeat of an authenticated submission UUID replays the stored terminal outcome without another model call.
3. **not covered** — Reusing the UUID with different input is rejected.
4. **covered** — An explicit retry uses a new UUID, names the prior failed attempt, and stays under the original interaction.
5. **not covered** — Each attempt can have only one direct retry.

### support-desk-boardlight-judge-disagreements

**Question** What did the Boardlight evaluation find that passing structural checks and a perfect Faithfulness score could still miss?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2988.37 · retrieval 338.85 · generation 2649.4637089781463
- Tokens · query input 21 · generation input 1408 · generation output 300
- Estimated cost (USD) · total 0.00240642 · query 0.00000042 · generation 0.002406

> The Boardlight evaluation found that a response could pass every structural check and still make a wrong or unsupported claim. In the reported runs, one draft scored 1.00 on Faithfulness despite failing to clarify which set of link instructions applied, and another scored 1.00 even though human review rejected its implication about workspace membership. It also noted a control case that passed all structural checks while claiming 90 boards from a source that actually allowed only three, showing that matching a citation does not prove the citation supports the claim. &#91;1&#93;

Required facts: 0/3 judged facts covered · 3/3 reviewed.

1. **not covered** — The Q11 fixture passed the structural checks while claiming 90 boards from BL-PLANS, which says the limit is three.
2. **not covered** — The Q10 draft gave both sets of link instructions instead of first clarifying which applied, despite scoring 1.00 in both paid runs.
3. **not covered** — In the repeat run, human review rejected Q01's implication that a Free workspace could have six members despite a 1.00 Faithfulness score.

### lab-current-answer-path-and-agentic-plan

**Question** What does Portfolio Retrieval Lab currently do when a reviewer submits a question, and where do multi-turn chat and agentic retrieval fit in its roadmap?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3256.59 · retrieval 308.91 · generation 2947.553128004074
- Tokens · query input 30 · generation input 1007 · generation output 302
- Estimated cost (USD) · total 0.00211485 · query 0.0000006 · generation 0.00211425

> When a reviewer submits a question, Portfolio Retrieval Lab’s Streamlit app sends it to FastAPI, which resolves the active reviewed index in PostgreSQL with pgvector, ranks excerpts by cosine similarity with deterministic tie-breaking, sends up to five excerpts to generation, and returns either a cited answer or an abstention if evidence is insufficient. &#91;1&#93;
>
> Multi-turn chat is planned for Phase 4, where deterministic multi-turn chat will be added first and then compared on the same corpus and conversations. &#91;2&#93;
>
> Agentic retrieval also fits in Phase 4, where the roadmap calls for comparing deterministic multi-turn chat against a single read-only retrieval agent that can decompose questions or retry within strict limits. &#91;2&#93;
>
> Enhanced retrieval, multi-turn chat, agentic retrieval, and routing are not implemented through Slice 2. &#91;2&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Streamlit sends the question to FastAPI through a typed client.
2. **covered** — FastAPI searches the active PostgreSQL/pgvector build using exact cosine ranking and sends up to five excerpts to generation.
3. **covered** — The current assistant is single-turn and returns a cited answer or abstains when evidence is insufficient.
4. **covered** — Phase 4 plans deterministic multi-turn chat before comparing it with a bounded read-only retrieval agent.

### lab-index-activation-and-rollback

**Question** In Portfolio Retrieval Lab, what identifies an index build, and how can someone check, activate, or roll back a build without losing the previous one?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.8888888888888888
- Latency (ms) · total 3267.91 · retrieval 322.72 · generation 2945.1339669758454
- Tokens · query input 31 · generation input 1214 · generation output 281
- Estimated cost (USD) · total 0.00217562 · query 0.00000062 · generation 0.002175

> An index build is identified by a build ID, which is a hash of the corpus version, chunking revision, embedding model, and embedding dimensions. &#91;1&#93;
>
> Someone can check or benchmark a candidate build by its ID against the pinned evaluation cases before explicitly activating it. &#91;1&#93;
>
> A failed build does not replace the current active index; the active pointer stays unchanged. Rolling back is done by reactivating a prior build, so the previous one is not lost. &#91;1&#93;
>
> If a build ID already exists, the system skips re-embedding; a new build publishes its metadata and chunks atomically in PostgreSQL. &#91;1&#93;

Required facts: 5/5 judged facts covered · 5/5 reviewed.

1. **covered** — The build ID hashes the corpus version, chunking revision, embedding model, and embedding dimensions.
2. **covered** — An existing build ID skips re-embedding.
3. **covered** — A new build publishes metadata and chunks atomically, and a failed build leaves the active pointer unchanged.
4. **covered** — A candidate can be queried or benchmarked by ID before explicit activation.
5. **covered** — Rollback reactivates a prior build.

### lab-evaluation-retrieval-versus-generation

**Question** When the Lab's Phase 3 vector rerun covered more required facts than Phase 2, what changed, and how does the benchmark distinguish a retrieval miss from an answer omission?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 0.9
- Latency (ms) · total 4267.71 · retrieval 537.30 · generation 3730.3527609910816
- Tokens · query input 36 · generation input 1449 · generation output 470
- Estimated cost (USD) · total 0.00320247 · query 0.00000072 · generation 0.00320175

> In the Phase 3 clean vector rerun, retrieval did not change; the same ranked evidence ranges and sent excerpts were used as in Phase 2. What changed was answer quality: required-fact coverage improved from 29/42 to 34/42 even though the retrieved evidence was identical. &#91;1&#93; &#91;2&#93; &#91;3&#93;
>
> The benchmark distinguishes a retrieval miss from an answer omission by checking the saved answer against the exact excerpts sent to generation. If a required fact is supported in the sent excerpts but missing from the answer, it is a generation omission; if the expected line ranges are not covered by the retrieved or sent evidence, that is a retrieval or context-cutoff miss. The report says the remaining missing or partial facts in Phase 3 were all supported in the sent excerpts, so they were omissions, not retrieval misses. &#91;2&#93; &#91;4&#93; &#91;1&#93;

Required facts: 2/3 judged facts covered · 3/3 reviewed.

1. **covered** — Required-fact coverage rose from 29/42 to 34/42 with the same ranked evidence and sent excerpts.
2. **not covered** — Recall@5 measures coverage in the first five hits, while sent-evidence coverage measures the excerpts actually sent to generation.
3. **covered** — The eight facts still missing or partial all had support in the sent excerpts, so they were generation omissions.

### compare-google-sign-in-and-group-authorization

**Question** After Google/Cognito sign-in, which component owns browser authentication in Support Desk and Portfolio Retrieval Lab, what credentials reach FastAPI, and which group does each API require?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3007.55 · retrieval 328.98 · generation 2678.5239360760897
- Tokens · query input 35 · generation input 1357 · generation output 386
- Estimated cost (USD) · total 0.00275545 · query 0.0000007 · generation 0.00275475

> In Support Desk, Streamlit owns the browser authentication flow and application session after Google/Cognito sign-in. It receives the redirect, then forwards only the Cognito access token to FastAPI. FastAPI requires membership in the operators group. &#91;1&#93;
>
> In Portfolio Retrieval Lab, the ALB owns the browser sign-in and session refresh. Streamlit forwards the ALB assertion and the Cognito access token to FastAPI, and FastAPI requires the reviewers group. &#91;2&#93;

Required facts: 5/5 judged facts covered · 5/5 reviewed.

1. **covered** — Support Desk's Streamlit UI owns the OIDC browser sign-in and application session.
2. **covered** — Support Desk forwards only the Cognito access token and requires the operators group.
3. **covered** — Portfolio Retrieval Lab's ALB manages browser sign-in.
4. **covered** — The Lab forwards both the ALB-signed identity assertion and the Cognito access token for verification.
5. **covered** — The Lab requires matching subjects and membership in the reviewers group.

### compare-phoenix-failure-traces

**Question** What did the local Phoenix smoke checks show when a reference lookup failed in Support Desk versus when generation timed out in Portfolio Retrieval Lab?

- Expected answered. Observed answered.
- Recall 1.0 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 2128.12 · retrieval 438.63 · generation 1689.4302080618218
- Tokens · query input 27 · generation input 858 · generation output 184
- Estimated cost (USD) · total 0.00147204 · query 0.00000054 · generation 0.0014715

> In Support Desk, the rejected reference-lookup smoke check recorded &#96;lookup&#95;failed&#96; in the tool span and the request returned HTTP 502. &#91;2&#93;
>
> In Portfolio Retrieval Lab, the local smoke check with a forced generation timeout returned HTTP 504. &#91;1&#93;

Required facts: 1/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Support Desk links the POST /questions request, agent run, and reference lookup tool spans.
2. **covered** — The rejected lookup recorded lookup&#95;failed on the tool span and returned HTTP 502.
3. **not covered** — The Lab links UI and API activity across retrieval and generation, with a trace ID in the API request&#95;completed log.
4. **not covered** — The Lab's forced generation timeout returned HTTP 504, appeared in a five-span trace, and incremented the provider timeout metric.

### compare-dvc-and-mlflow-use

**Question** Both Diabetes Prediction and Celebrity Faces use DVC and MLflow. What data does each project version, and what does each record or publish through MLflow?

- Expected answered. Observed abstained (`model_abstained`).
- Recall 0.5 · citations — · outcome match fail · Faithfulness `abstained`
- Latency (ms) · total 2459.72 · retrieval 317.52 · generation 2142.1811919426546
- Tokens · query input 31 · generation input 831 · generation output 254
- Estimated cost (USD) · total 0.00176687 · query 0.00000062 · generation 0.00176625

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
- Latency (ms) · total 1714.38 · retrieval 456.17 · generation 1258.1798260798678
- Tokens · query input 16 · generation input 1007 · generation output 45
- Estimated cost (USD) · total 0.00095807 · query 0.00000032 · generation 0.00095775

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### characters-standalone-release-date

**Question** On what date will Chat Buddy Characters launch as a standalone application?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1701.01 · retrieval 308.88 · generation 1392.1187940286472
- Tokens · query input 13 · generation input 1090 · generation output 46
- Estimated cost (USD) · total 0.00102476 · query 0.00000026 · generation 0.0010245

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### celebrity-pretrained-held-out-accuracy

**Question** What held-out test accuracy did the ImageNet-pretrained classifier achieve in Celebrity Faces?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1503.00 · retrieval 365.00 · generation 1137.9898199811578
- Tokens · query input 17 · generation input 871 · generation output 59
- Estimated cost (USD) · total 0.00091909 · query 0.00000034 · generation 0.00091875

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.

### diabetes-live-sagemaker-endpoint-url

**Question** What is the current public HTTPS URL of the deployed Diabetes Prediction SageMaker inference endpoint?

- Expected abstained. Observed abstained (`model_abstained`).
- Recall — · citations — · outcome match pass · Faithfulness `abstained`
- Latency (ms) · total 1576.91 · retrieval 524.97 · generation 1051.9222589209676
- Tokens · query input 17 · generation input 1331 · generation output 45
- Estimated cost (USD) · total 0.00120109 · query 0.00000034 · generation 0.00120075

> I don't have enough evidence in the portfolio to answer that question.

Required facts: none.
