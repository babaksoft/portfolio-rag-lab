# Support Desk

## Implemented

Support Desk is a Python learning project for **Boardlight**, a fictional team task-board SaaS with Free and Pro workspaces. An operator submits a product question in Streamlit, which calls FastAPI. When inference is enabled, an OpenAI Agents SDK agent uses a reference-lookup tool to consult the authored `boardlight-v1` pack and returns an **unreviewed draft** with source IDs and versions or an explicit evidence gap. When evidence is insufficient, the current response explains the gap, gives a concrete next step, and returns an empty evidence list. PostgreSQL stores the question, draft, and any evidence so the submitting operator can reopen them in **Saved drafts**, even when inference is disabled.

## Planned

Authorized account investigation and case review and resolution remain planned. The current flow can explain general account checks but cannot verify a customer's payment, subscription, or membership status. Proposing knowledge improvements is an intended use case, not an implemented workflow; proposals require operator review, and new product rules belong in a reviewed reference-pack revision.

## Source files

- `README.md`
- `docs/product/boardlight/README.md`
- `docs/learning/slice-1.8.md`
