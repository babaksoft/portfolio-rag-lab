"""Split Markdown on headings and retain exact artifact line provenance."""

import re
from collections.abc import Iterator

from llama_index.core import Document
from llama_index.core.node_parser import MarkdownNodeParser

from portfolio_rag.application import EvidenceChunk
from portfolio_rag.infrastructure.corpus.loading import LoadedCorpus
from portfolio_rag.infrastructure.corpus.models import CorpusSource

CHUNKING_REVISION = "llamaindex-markdown-headings-v1"
_HEADING = re.compile(r"^(#+)[^\S\n]")


def prepare_chunks(corpus: LoadedCorpus) -> list[tuple[EvidenceChunk, str]]:
    """Prepare citable sections and their contextualized embedding inputs.

    Args:
        corpus:
            Verified manifest and Markdown in manifest order.

    Returns:
        Evidence chunks paired with their embedding texts in source order.

    Raises:
        ValueError:
            A parser section cannot be mapped to the original Markdown.
    """
    parser = MarkdownNodeParser(include_prev_next_rel=False)
    return [
        prepared
        for source, document in zip(
            corpus.manifest.sources, corpus.documents, strict=True
        )
        for prepared in _prepare_document(parser, source, document)
    ]


def _prepare_document(
    parser: MarkdownNodeParser, source: CorpusSource, document: str
) -> Iterator[tuple[EvidenceChunk, str]]:
    """Map parser sections to consecutive LF-delimited ranges in the source.

    Args:
        parser:
            Heading splitter used by this revision of the chunking strategy.
        source:
            Manifest entry for this Markdown file.
        document:
            Verified Markdown text.

    Yields:
        Verbatim chunks and embedding text with the parent heading path.

    Raises:
        ValueError:
            Normalized parser text does not match the original line range.
    """
    lines = document.split("\n")
    cursor = 0
    for node in parser.get_nodes_from_node(Document(text=document)):
        while cursor < len(lines) and not lines[cursor].strip():
            cursor += 1
        end = cursor + node.text.count("\n") + 1
        excerpt = "\n".join(lines[cursor:end])
        # The parser strips outer whitespace and normalizes the heading separator.
        if _HEADING.sub(r"\1 ", excerpt, count=1).strip() != node.text:
            raise ValueError(
                f"Cannot map Markdown section to {source.source_id}:{cursor + 1}"
            )

        if end > cursor + 1 or not _HEADING.match(excerpt):
            chunk = EvidenceChunk(
                source_id=source.source_id,
                origin_url=str(source.origin_url),
                start_line=cursor + 1,
                end_line=end,
                text=excerpt,
            )
            heading_path = str(node.metadata["header_path"]).strip("/")
            embedding_text = f"{heading_path}\n\n{excerpt}" if heading_path else excerpt
            yield chunk, embedding_text
        cursor = end
