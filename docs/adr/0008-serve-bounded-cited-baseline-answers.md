# ADR-0008: Serve bounded, cited baseline answers

- **Status:** Accepted
- **Date:** 2026-12-01

[ADR-0009](0009-defer-required-cloud-verification-to-phase-5.md) sets the
delivery timing for live verification.

## Context

Phase 1 Slice 4 connects the authenticated message API to the active portfolio
index. The small reviewed corpus and fixed retrieval path let us establish a
reproducible generation baseline. Each retrieved excerpt comes from versioned
generated Markdown and may summarize several upstream files.

## Decision

Use the OpenAI Responses API with `gpt-5.4-mini-2026-03-17`, low reasoning, and
structured outputs for single-turn answers. Keep the existing top-k of five.
Allow at most 8,000 generation input tokens, including the question, instructions,
and response schema, and 1,024 output tokens, including reasoning. Drop whole
excerpts from the bottom of the ranking if the request exceeds the input cap.
Allow one query embedding call and one generation call per request with zero
automatic provider retries.

Start with timeouts of five seconds for query embedding, 12 seconds for
generation, 20 seconds for the API message request, and 25 seconds for the
Streamlit client's wait. Capture generation duration, outcome, requested and
returned model IDs, and token usage when available. Follow
[ADR-0006](0006-instrument-rag-and-monitor-application-health.md) for telemetry
content and correlation.

Return `answered` with citations or `abstained` when the selected evidence is
insufficient. Ask the model to cite factual claims using request-local chunk IDs.
The API resolves those IDs against the excerpts actually sent to the model.
Return a safe, correlated error for missing or invalid citations, malformed
model output, an unavailable index, or a provider failure.

When a reviewer opens a citation in Streamlit, show the retrieved excerpt, source
ID, corpus version, and inclusive Markdown line range. Label the existing
commit-pinned origin URL **Upstream provenance**. If the UI later offers a
line-level permalink, point it to the generated Markdown at the Git commit that
published that corpus version. The existing evidence metadata supports the
initial citation display.

## Consequences

Start live verification with one known answerable case and one known abstention
case on the reviewed corpus. Limit the paid smoke test to six requests. Review
whether the cited excerpts support the factual claims as well as whether the
answer includes the required facts. Resolving a citation ID establishes which
excerpt the model cited. Evidence review establishes what that excerpt supports.

## Alternatives considered

GPT-6.2 Sol and Astra are affordable for limited experiments on the small corpus.
The Mini snapshot gives us a fixed model for the first baseline. Use
`gpt-6.2-sol` as the first comparison when Mini misses required facts or
mishandles abstention. Hold the retrieved excerpts, their order, and the prompt
fixed to isolate the generator's contribution.

Linking directly to upstream file lines would require explicit mappings from
summary passages to the original files. The reviewed Markdown excerpt gives
the reviewer the exact text used by the generator with the current corpus.
