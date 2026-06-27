from __future__ import annotations

from tools.indexing import index_papers
from tools.pdf_parser import normalize_pdf_source, papers_path_for, parse_pdf_to_markdown
from utils.chunking_paper import normalize_section_title
from utils.qdrant_db import fetch_chunks, paper_exists


def load_paper_markdown(link: str) -> dict:
    source, paper_id = normalize_pdf_source(link)
    path = papers_path_for(source)
    markdown = parse_pdf_to_markdown(source, out_path=path)
    return {
        "url": source,
        "paper_id": paper_id,
        "path": str(path),
        "lines_count": len(markdown.splitlines()),
        "chars_count": len(markdown),
    }


def ensure_paper_indexed(link: str | None = None, paper_id: str | None = None) -> dict:
    if not link and not paper_id:
        raise ValueError("Either link or paper_id must be provided")

    if link:
        source, normalized_paper_id = normalize_pdf_source(link)
    else:
        normalized_paper_id = paper_id or ""
        source = f"https://arxiv.org/pdf/{normalized_paper_id}"

    if paper_exists(paper_id=normalized_paper_id):
        return {
            "indexed_now": False,
            "url": source,
            "paper_id": normalized_paper_id,
        }

    result = index_papers([source])
    if result["failed"]:
        error = result["failed"][0].get("error", "indexing failed")
        raise RuntimeError(error)

    return {
        "indexed_now": True,
        "url": source,
        "paper_id": normalized_paper_id,
        "index_result": result["indexed"][0] if result["indexed"] else None,
    }


def list_indexed_sections(link: str) -> list[str]:
    indexed = ensure_paper_indexed(link=link)
    chunks = fetch_chunks(paper_id=indexed["paper_id"])
    sections: list[str] = []
    seen: set[str] = set()

    for chunk in chunks:
        section = chunk.get("section_normalized")
        if section and section not in seen:
            seen.add(section)
            sections.append(section)

    return sections


def section_text(link: str, section: str) -> tuple[dict, str]:
    indexed = ensure_paper_indexed(link=link)
    normalized_section = normalize_section_title(section)
    chunks = fetch_chunks(
        paper_id=indexed["paper_id"],
        section_normalized=normalized_section,
    )
    if not chunks:
        available = list_indexed_sections(link)
        raise ValueError(
            f"Section '{section}' was not found. Available sections: {available}"
        )

    text = "\n\n".join(chunk.get("document", "") for chunk in chunks)
    return indexed | {"section_normalized": normalized_section}, text
