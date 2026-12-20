# Portfolio Retrieval Lab

## Implemented

### Single-turn portfolio assistant — through Phase 3 Slice 2
Streamlit sends each question to FastAPI through a typed client. The API resolves the active reviewed index in PostgreSQL with pgvector, ranks excerpts by exact cosine similarity with deterministic source-ID and start-line tie-breaking, and sends up to five excerpts to generation. The assistant returns a cited answer or abstains when evidence is insufficient. Reviewers can expand citations in Streamlit to see the retrieved Markdown, corpus version, and line range. The stack runs as native development processes or as separate local containers.

### Reproducible local evaluation
The API and benchmark share the same validated retrieval configuration; the API uses the active build, while the benchmark pins an explicit build ID. Manifests record the retrieval strategy, effective cutoff, and index specification, and case records retain timings and usage for latency and cost analysis. On a disposable pgvector database, fixed providers produced identical ordered excerpts, cited answers, and abstentions through both paths. Rescoring the saved Phase 2 run reproduced its original scores byte-for-byte.

The clean vector rerun on 14 pinned regression cases achieved 100% Recall@5, 0.9583 MRR@5, all 15 expected evidence ranges in the excerpts sent to generation, both expected abstentions, and no execution errors. Required-fact coverage rose from 29/42 to 34/42 despite identical retrieved evidence, showing that answer quality can vary without a retrieval change. Separate tuning and held-out diagnostic cases give later experiments room to detect improvements.

## Planned

### From deterministic to bounded agentic retrieval
Phase 3 will test hybrid search and project-aware filtering independently, choose a further retrieval experiment based on observed failures, and evaluate whether a pre-generation evidence check saves calls without introducing too many false abstentions. Phase 4 will add deterministic multi-turn chat first, then compare it on the same corpus and conversations with one read-only retrieval agent that can decompose questions or retry within strict time, token, iteration, and tool limits. Phase 5 will use measured quality, latency, cost, and reliability to route requests to the least complex adequate path and verify the final cloud deployment. Enhanced retrieval, multi-turn chat, agentic retrieval, and routing are not implemented through Slice 2.

## Source files

- `README.md`
- `VISION.md`
- `PLAN.md`
- `docs/stages/04-phase-3-enhanced-deterministic-rag/IMPLEMENTATION.md`
