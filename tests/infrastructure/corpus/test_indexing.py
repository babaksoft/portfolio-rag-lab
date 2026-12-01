"""Verify Markdown evidence locations against the versioned artifacts."""

from pathlib import Path

import pytest

from portfolio_rag.infrastructure.corpus import load_corpus, load_evaluation_cases
from portfolio_rag.infrastructure.corpus.indexing import prepare_chunks

_PORTFOLIO = Path(__file__).resolve().parents[3] / "data" / "portfolio"


@pytest.mark.parametrize(
    "artifact",
    [
        _PORTFOLIO / "seed-v1",
        _PORTFOLIO
        / "releases"
        / "ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d",
    ],
)
def test_chunk_locations_cover_expected_evidence(artifact: Path) -> None:
    """Verify exact excerpts, preserved origins, and coverage of expected lines.

    Args:
        artifact:
            Seed or showcase version directory with reviewed evaluation cases.
    """
    corpus = load_corpus(artifact / "corpus")
    cases = load_evaluation_cases(artifact / "evaluation.json", corpus)
    chunks = prepare_chunks(corpus)
    documents = {
        source.source_id: (source, text.split("\n"))
        for source, text in zip(corpus.manifest.sources, corpus.documents, strict=True)
    }

    assert chunks == prepare_chunks(corpus)
    for chunk, embedding_text in chunks:
        source, lines = documents[chunk.source_id]
        assert chunk.text == "\n".join(lines[chunk.start_line - 1 : chunk.end_line])
        assert chunk.origin_url == str(source.origin_url)
        assert embedding_text.endswith(chunk.text)
    for case in cases.cases:
        for expected in case.expected_evidence:
            covered_lines = {
                number
                for chunk, _ in chunks
                if chunk.source_id == expected.source_id
                for number in range(chunk.start_line, chunk.end_line + 1)
            }
            assert covered_lines.issuperset(
                range(expected.start_line, expected.end_line + 1)
            )
