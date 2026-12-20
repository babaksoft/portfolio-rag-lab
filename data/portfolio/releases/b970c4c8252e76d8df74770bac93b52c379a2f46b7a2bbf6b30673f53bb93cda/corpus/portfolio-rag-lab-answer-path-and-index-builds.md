# Portfolio Retrieval Lab Vector Search and Cited Answers

## Implemented

### From approved corpus to active index
- The corpus manifest records ordered source IDs, commit-pinned public origins, and SHA-256 hashes of the exact Markdown bytes. The hash of the canonical manifest identifies the corpus version, and the reviewed evaluation cases pin that same version.
- LlamaIndex splits the Markdown into heading sections, skipping headings without body text and adding parent heading context to the embedding input. The stored evidence retains the exact excerpt, source ID, one-based inclusive artifact line range, and upstream URL. Documents and queries use `text-embedding-3-small` with 1,536 dimensions.
- The build ID hashes the corpus version, chunking revision, embedding model, and dimensions. An existing ID skips re-embedding; a new build publishes its metadata and chunks atomically in PostgreSQL. Operators query or benchmark a candidate by ID against the pinned evaluation cases before explicitly activating it. A failed build leaves the active pointer unchanged, and rollback means reactivating a prior build.

### From query to cited answer
- The baseline searches only the selected build. pgvector ranks by exact cosine distance (`<=>`, lowest first) and returns up to five chunks. Equal distances break by source ID under `C` collation, then by ascending start line.
- The single-turn generator uses structured output with `gpt-5.4-mini-2026-03-17`. It drops whole excerpts from the bottom of the ranking to fit the 8,000-token input budget, which includes the question, instructions, and response schema. Output is capped at 1,024 tokens, including reasoning.
- The API resolves request-local citation IDs only against the excerpts actually sent to generation, not all retrieved hits. Citations show the exact excerpt, corpus version, source ID, and artifact line range; the commit-pinned URL is upstream provenance, not a line-level citation. Resolution verifies which excerpt was cited, not whether it supports the claim. Insufficient evidence yields an abstention without citations; missing or invalid citations on an answer yield a safe error instead.

## Source files

- `data/portfolio/README.md`
- `docs/stages/02-phase-1-deterministic-baseline-rag/IMPLEMENTATION.md`
- `docs/adr/0008-serve-bounded-cited-baseline-answers.md`
- `src/portfolio_rag/infrastructure/db/repositories/retrieval.py`
