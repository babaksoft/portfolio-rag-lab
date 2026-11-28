# Support Desk

## Implemented

**General product guidance for Boardlight**, a fictional task-board SaaS with Free and Pro workspaces. An authorized operator submits a question through Streamlit; FastAPI returns a structured, unreviewed draft with versioned citations or an explicit `insufficient_evidence` result. The draft is guidance, not verification of a customer’s payment, membership, or subscription status.

The OpenAI Agents SDK exposes `lookup_references`, a read-only tool for four packaged v1 Markdown sources covering plans, upgrades, access, and troubleshooting. The agent selects sources by ID, with at most two lookups and four unique sources per lookup. The application rejects drafts that skip lookup or cite a source not returned in that run. This verifies citation provenance, not whether a source supports a claim. In the recorded live smoke test, the board-capacity answer met the evidence expectation; the refund question returned `insufficient_evidence` and cited the plan and upgrade documents it inspected, which do not establish that no separate refund policy exists.

## Planned

Investigate account issues, review and resolve support cases, and propose knowledge improvements. Account tools, saved-interaction browsing, and case workflows are not yet implemented. Support responses and knowledge proposals require operator review.

## Source files

- `README.md`
- `src/support_desk/api/routes/questions.py`
- `src/support_desk/infrastructure/agent.py`
- `src/support_desk/infrastructure/references.py`
