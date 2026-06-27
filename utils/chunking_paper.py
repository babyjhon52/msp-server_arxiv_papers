from __future__ import annotations

import re
from pathlib import Path


SECTION_RE = re.compile(r"^#{2,6}\s+(?P<title>.+?)\s*$", re.MULTILINE)


def split_sections(markdown: str) -> list[dict]:
    matches = list(SECTION_RE.finditer(markdown))
    sections: list[dict] = []

    for index, match in enumerate(matches):
        title = match.group("title").strip()
        start = match.end()
        end = matches[index + 1].start() if index + \
            1 < len(matches) else len(markdown)
        content = markdown[start:end].strip()

        sections.append(
            {
                "normalized_title": normalize_section_title(title),
                "content": content,
            }
        )

    return sections


def normalize_section_title(title: str) -> str:
    title = re.sub(r"^\d+(\.\d+)*\.?\s*", "", title)
    title = re.sub(r"^[ivx]+\.?\s*", "", title, flags=re.IGNORECASE)
    title = re.sub(r"^[a-z](\.\d+)*\.\s*", "", title, flags=re.IGNORECASE)
    return title.strip().lower()


def _paragraphs(text: str) -> list[str]:
    return [paragraph.strip() for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()]


def chunk_markdown(
    markdown: str,
    paper_id: str,
    source_link: str,
    target_chars: int = 3000,
    skip_references: bool = True,
) -> list[dict]:
    chunks: list[dict] = []

    for section in split_sections(markdown):
        section_name = section["normalized_title"]
        if skip_references and section_name in {"references", "reference"}:
            continue

        current_parts: list[str] = []
        current_len = 0

        for paragraph in _paragraphs(section["content"]):
            if current_parts and current_len + len(paragraph) > target_chars:
                text = "\n\n".join(current_parts)
                chunks.append(
                    {
                        "paper_id": paper_id,
                        "chunk_id": f"{paper_id}_{len(chunks) + 1:04d}",
                        "chunk_index": len(chunks),
                        "section_normalized": section_name,
                        "source_link": source_link,
                        "text": text,
                    }
                )
                current_parts = []
                current_len = 0

            current_parts.append(paragraph)
            current_len += len(paragraph)

        if current_parts:
            text = "\n\n".join(current_parts)
            chunks.append(
                {
                    "paper_id": paper_id,
                    "chunk_id": f"{paper_id}_{len(chunks) + 1:04d}",
                    "chunk_index": len(chunks),
                    "section_normalized": section_name,
                    "source_link": source_link,
                    "text": text,
                }
            )

    return chunks