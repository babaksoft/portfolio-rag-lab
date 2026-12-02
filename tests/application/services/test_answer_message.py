"""Check citation resolution against the received evidence prefix."""

from unittest.mock import AsyncMock, Mock

import pytest

from portfolio_rag.application import (
    AnswerError,
    EvidenceChunk,
    GeneratedAnswer,
    IndexSpecification,
    ProposedAnswer,
    ProposedClaim,
    RankedEvidence,
    RetrievalResult,
)
from portfolio_rag.application.services import AnswerMessageService

pytestmark = [pytest.mark.anyio, pytest.mark.parametrize("anyio_backend", ["asyncio"])]


@pytest.mark.parametrize(
    ("text", "chunk_ids"),
    [("Claim", ()), ("Claim", (0,)), ("Claim", (2,)), ("Claim [9]", (1,))],
)
async def test_rejects_missing_or_unsent_citations(
    text: str, chunk_ids: tuple[int, ...]
) -> None:
    """Reject missing citations and citations to pruned or unknown evidence.

    Args:
        text:
            Proposed passage, possibly containing an untrusted inline citation.
        chunk_ids:
            IDs suggested by the generator for a single claim.
    """
    index = IndexSpecification(
        corpus_version="a" * 64, chunking_revision="test", embedding_model="fake"
    )
    excerpt = EvidenceChunk(
        source_id="portfolio",
        origin_url="https://example.com/commit",
        start_line=2,
        end_line=3,
        text="Retrieved excerpt",
    )
    ranked = RankedEvidence(chunk=excerpt, distance=0.1)
    retrieval = Mock(
        execute=AsyncMock(
            return_value=RetrievalResult(index=index, evidence=(ranked, ranked))
        )
    )
    proposal = GeneratedAnswer(
        proposal=ProposedAnswer(
            status="answered",
            claims=(ProposedClaim(text=text, chunk_ids=chunk_ids),),
        ),
        excerpt_count=1,
    )
    generator = Mock(generate=AsyncMock(return_value=proposal))
    service = AnswerMessageService(retrieval, generator)

    with pytest.raises(AnswerError) as error:
        await service.execute("question")

    assert error.value.code == "invalid_answer"
    retrieval.execute.assert_awaited_once_with("question")
    generator.generate.assert_awaited_once_with(
        "question", (excerpt.text, excerpt.text)
    )
