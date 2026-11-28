# Portfolio Retrieval Lab

## Implemented

Portfolio Retrieval Lab is a portfolio Q&A project designed to compare deterministic and bounded agentic retrieval on quality, latency, cost, and reliability. The current Streamlit UI handles interaction and rendering and calls FastAPI through a typed HTTP client; it does not access the database or model providers directly. FastAPI validates the request, resolves caller identity, and delegates `POST /v1/messages` to an application service. Valid messages receive the same explicitly non-factual response, with `is_placeholder: true` and a correlation ID. The live endpoint does not retrieve evidence or generate factual answers.

The seed corpus contains two verbatim, commit-pinned ADRs. Three hand-authored evaluation cases pin the corpus version: two expect answers supported by cited Markdown lines, and one expects abstention because neither source specifies a retention period. The offline validator checks the manifest, exact file set, content hashes, case structure, version match, and whether cited line ranges resolve to nonblank text. It does not assess factual support or run retrieval; the cited facts and abstention rationale were reviewed separately.

## Planned

Add live deterministic retrieval and evidence-grounded answers with citations, then evaluate bounded agentic retrieval against that baseline. Factual claims must be supported by evidence selected for the current turn; conversation history can clarify intent but is not evidence.

## Source files

- `README.md`
- `DESIGN.md`
- `src/portfolio_rag/api/routes/messages.py`
- `src/portfolio_rag/application/services/answer_message.py`
- `data/portfolio/README.md`
- `docs/stages/02-phase-1-deterministic-baseline-rag/IMPLEMENTATION.md`
- `scripts/validate_corpus.py`
- `src/portfolio_rag/infrastructure/corpus/loading.py`
