"""Retrieve, generate, and resolve citations for one portfolio message."""

import re

from portfolio_rag.application.answers import (
    AnswerCitation,
    AnswerError,
    AnswerGenerator,
    AnswerMessageResult,
    GeneratedAnswer,
)
from portfolio_rag.application.retrieval import (
    InvalidQueryEmbeddingError,
    RetrievalIndexUnavailableError,
    RetrievalResult,
)
from portfolio_rag.application.services.retrieve_evidence import RetrieveEvidenceService

_INLINE_CITATION = re.compile(r"\[\s*[0-9]+\s*\]")
_ABSTENTION = "I don't have enough evidence in the portfolio to answer that question."


class AnswerMessageService:
    """Answer one message using the active portfolio index."""

    def __init__(
        self, retrieval: RetrieveEvidenceService, generator: AnswerGenerator
    ) -> None:
        """Bind the retrieval and generation dependencies.

        Args:
            retrieval:
                Use case that retrieves over the active index.
            generator:
                Generator that accepts ranked excerpts.
        """
        self._retrieval: RetrieveEvidenceService = retrieval
        self._generator: AnswerGenerator = generator

    async def execute(self, message: str) -> AnswerMessageResult:
        """Generate an answer and resolve every citation against sent evidence.

        Args:
            message:
                Validated nonblank question.

        Returns:
            Cited answer or a user-visible abstention.

        Raises:
            AnswerError:
                The index is unavailable, a provider failed, or its answer is invalid.
        """
        try:
            retrieval = await self._retrieval.execute(message)
        except RetrievalIndexUnavailableError:
            raise AnswerError("index_unavailable") from None
        except InvalidQueryEmbeddingError:
            raise AnswerError("provider_unavailable") from None

        excerpts = tuple(item.chunk.text for item in retrieval.evidence)
        if not excerpts:
            return _abstain()

        generated = await self._generator.generate(message, excerpts)
        return _resolve_answer(retrieval, generated)


def _abstain() -> AnswerMessageResult:
    """Build the standard abstention for insufficient evidence.

    Returns:
        The standard user-visible abstention.
    """
    return AnswerMessageResult(status="abstained", answer=_ABSTENTION, citations=())


def _resolve_answer(
    retrieval: RetrievalResult, generated: GeneratedAnswer
) -> AnswerMessageResult:
    """Resolve the proposed chunk IDs in the prefix actually sent to generation.

    Args:
        retrieval:
            Original ranked evidence and its index version.
        generated:
            Structured proposal and the size of the selected prefix.

    Returns:
        The resolved answer or a standard abstention.

    Raises:
        AnswerError:
            The proposal contradicts its status or has missing or unknown citations.
    """
    proposal = generated.proposal
    if generated.excerpt_count > len(retrieval.evidence):
        raise AnswerError("invalid_answer")
    if proposal.status == "abstained" and not proposal.claims:
        return _abstain()
    if proposal.status != "answered" or not proposal.claims:
        raise AnswerError("invalid_answer")

    passages: list[str] = []
    cited_ids: dict[int, None] = {}
    for claim in proposal.claims:
        text = claim.text.strip()
        chunk_ids = tuple(dict.fromkeys(claim.chunk_ids))
        if (
            not text
            or _INLINE_CITATION.search(text)
            or not chunk_ids
            or any(
                not 1 <= chunk_id <= generated.excerpt_count for chunk_id in chunk_ids
            )
        ):
            raise AnswerError("invalid_answer")
        markers = " ".join(f"[{chunk_id}]" for chunk_id in chunk_ids)
        passages.append(f"{text} {markers}")
        cited_ids.update(dict.fromkeys(chunk_ids))

    citations = tuple(
        AnswerCitation(
            **retrieval.evidence[chunk_id - 1].chunk.model_dump(),
            chunk_id=chunk_id,
            corpus_version=retrieval.index.corpus_version,
        )
        for chunk_id in cited_ids
    )
    return AnswerMessageResult(
        status="answered", answer="\n\n".join(passages), citations=citations
    )
