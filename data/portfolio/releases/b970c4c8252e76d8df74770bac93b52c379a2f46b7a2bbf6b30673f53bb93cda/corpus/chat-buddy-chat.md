# Chat Buddy Chat

## Implemented

### Chat context budget
Chat separates what is **eligible** from what **fits**. Prompt capacity is the selected model’s context window minus fixed prompt overhead and the requested output limit (or the model’s default reserve). The model’s token counter measures the formatted messages, including headers. The current input appears exactly once; it, the active conversation summary, and the configured minimum of recent uncovered complete turns are mandatory when present. Chat then tries active memories in most-recently-updated order, followed by additional uncovered turns newest first. Oversized optional items are skipped whole, and selected turns are sent chronologically. Pending, failed, interrupted, and partial output never enter history context. Oversized current input fails before any model call; if mandatory context still cannot fit after summary handling, Chat fails before creating a generation attempt or calling the response provider.

### Rolling summaries
When all eligible formatted context exceeds the configured trigger (initially 85% of prompt capacity), Chat can compress the oldest uncovered complete turns into the prior summary, leaving recent turns verbatim (initially two). The summary preserves a compressed account of one conversation’s completed history, not a verbatim transcript or a shared memory. Each durable version records its predecessor and the newest assistant message it covers, so later updates do not reprocess covered turns. Chat can compact an oversized summary without changing its checkpoint, and a failed update leaves the last durable version active.

### Extracted memory and isolation
Memory extraction runs on the exact committed user/assistant pair, not on summaries or partial turns. Each logical memory has a stable ID, a current revision, and provenance linking an extraction to its source turn or a user correction to the revision it superseded. Users can inspect provenance, correct active memories, exclude them reversibly, reactivate them, or permanently purge their revision history and provenance. Deleting a source conversation removes its summaries but leaves extracted memories intact and marks their source unavailable. Only current active revisions are eligible across Chat conversations, and inclusion still depends on the prompt budget. Characters never receives Chat memories or summaries: the areas share a Streamlit navigation shell and can use the same PostgreSQL database, but own separate prompts, repositories, provider configuration, schemas, and migrations, with no cross-area imports or queries.

## Planned

Characters is intended to become a standalone application. The existing separation is designed to make that a packaging and deployment change rather than a split of shared domain models or data.

## Source files

- `README.md`
- `docs/decisions/013-separate-chat-and-characters-areas.md`
- `docs/decisions/017-chat-context-budgeting.md`
- `docs/decisions/018-chat-rolling-summaries.md`
- `docs/decisions/019-chat-memory-lifecycle.md`
- `src/chat_buddy/chat/application/context_builder.py`
- `src/chat_buddy/chat/application/service/rolling_summary_service.py`
- `src/chat_buddy/chat/application/service/memory_extraction_service.py`
- `src/chat_buddy/chat/application/service/memory_management_service.py`
