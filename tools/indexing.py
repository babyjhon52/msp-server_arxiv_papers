from __future__ import annotations

from tools.pdf_parser import normalize_pdf_source, output_path_for, parse_pdf_to_markdown
from utils.chunking_paper import chunk_markdown
from utils.qdrant_db import add_chunks


def index_papers(links: list[str]) -> dict:
    indexed: list[dict] = []
    failed: list[dict] = []

    for link in links:
        try:
            source, paper_id = normalize_pdf_source(link)
            chunks = chunk_markdown(
                parse_pdf_to_markdown(source, out_path=True),
                source_link=source,
                paper_id=paper_id,
            )
            chunks_count = add_chunks(chunks)

            indexed.append(
                {
                    "url": link,
                    "chunks_count": chunks_count,
                }
            )
        except Exception as exc:
            failed.append(
                {
                    "url": link,
                    "error": str(exc),
                }
            )

    return {
        "indexed": indexed,
        "failed": failed,
    }
