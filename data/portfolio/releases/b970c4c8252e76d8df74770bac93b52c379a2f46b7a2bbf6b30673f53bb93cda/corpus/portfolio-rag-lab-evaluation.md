# Portfolio Retrieval Lab Benchmark and Reproducible Retrieval

## Implemented

### Pinned portfolio benchmark
- The benchmark pins a four-document corpus release and the exact `evaluation.json` bytes by SHA-256. It contains 14 cases: 12 answerable cases with 42 numbered required facts and 15 expected evidence ranges, plus two cases that should abstain. The Lab questions are evaluated against the pinned snapshot, not the current API.
- The local runner uses the normal single-turn answer path and one validated index build for every case. It saves the exact dataset bytes, a versioned run manifest, and ordered case records. Those records distinguish **ranked retrieval hits** from the **exact excerpts sent to generation**, in citation-ID order, and retain the answer and citations or execution error, timings, and available provider usage. Missing usage leaves the affected cost unknown; skipped calls cost zero.

### What the checks measure
- **Recall@5** checks whether the union of the first five same-source hits fully covers each expected line range. Sent-evidence coverage applies the same rule to the excerpts actually passed to the model. **Citation validity** checks marker and excerpt identity against that sent context; a citation to a retrieved-but-unsent excerpt is invalid. A separate claim review checks whether the cited excerpts actually support the associated claim.
- **Ragas Faithfulness** judges the saved answer against the original question and the ordered sent excerpts, not all ranked hits. Each pass saves its judge configuration and case results separately. The calibrated OpenAI Responses judge distinguished supported claims from claims found only in unsent context, but scored a claim-free calibration answer zero rather than leaving it undefined.
- **Required-fact review** measures completeness and correctness separately from faithfulness. Reviewers judge numbered facts against the saved answer; partial coverage does not count. The report ties judgments to the saved input digests and shows review progress and facts that could not be reviewed because no answer was returned.
- The Phase 2 baseline had full recall on all 12 answerable cases, 12/12 valid citations, 14/14 correct outcomes, 93.24% mean Faithfulness, and 29/42 required facts covered. The clean Phase 3 vector rerun had the same ranked evidence ranges and sent excerpts for all 14 cases. All 15 expected ranges reached generation, citation validity remained 12/12, and both abstentions were correct. Faithfulness rose to 99.02% and fact coverage to 34/42. All eight remaining missing or partial facts had support in the sent excerpts: they were generation omissions, not retrieval or context-cutoff misses.

### Phase 3 Slice 2: shared retrieval configuration
- The API and benchmark use the same validated startup setting for vector retrieval: exact cosine ranking, a cutoff of five, and ties broken by source ID and starting line. The API resolves the active build; the benchmark pins the supplied build ID. New manifests record the strategy and effective cutoff alongside the index specification. Scoring and reporting still accept v1 manifests and use their recorded cutoff for the vector baseline.
- With fixed providers on a migrated pgvector database, both paths produced identical ordered excerpts, cited answers, and abstention. Rescoring the saved Phase 2 run reproduced the original scores byte-for-byte.

## Planned

Use the pinned 14 cases for regression checks and separate five-case tuning and final diagnostic splits to compare hybrid retrieval, project scoping, and evidence sufficiency one change at a time. Test further evidence selection only when saved case evidence identifies a specific failure. Reserve the final split for frozen configurations; Slice 2 did not deliver these candidate strategies.

## Source files

- `docs/stages/03-phase-2-evaluation-foundation/IMPLEMENTATION.md`
- `docs/stages/04-phase-3-enhanced-deterministic-rag/COMPARISON-PROTOCOL.md`
- `docs/stages/04-phase-3-enhanced-deterministic-rag/IMPLEMENTATION.md`
