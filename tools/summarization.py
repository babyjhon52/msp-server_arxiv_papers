from __future__ import annotations

import os

from openai import OpenAI

from tools.papers import list_indexed_sections, section_text


DEFAULT_SUMMARY_MODEL = "gpt-4.1-mini"
MAX_SECTION_CHARS = 60000


def _summarize_text(text: str, prompt: str | None = None) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    client = OpenAI(api_key=api_key)
    model = os.getenv("OPENAI_SUMMARY_MODEL", DEFAULT_SUMMARY_MODEL)
    summary_prompt = prompt or (
        "Summarize this scientific paper section in Russian. "
        "Focus on the goal, methods, key results, limitations, and important terms."
    )
    clipped_text = text[:MAX_SECTION_CHARS]

    response = client.responses.create(
        model=model,
        input=[
            {
                "role": "system",
                "content": (
                    "You summarize scientific papers accurately. "
                    "Do not invent details that are absent from the provided text."
                ),
            },
            {
                "role": "user",
                "content": f"{summary_prompt}\n\nSECTION TEXT:\n{clipped_text}",
            },
        ],
    )
    return response.output_text


def summarize_section(link: str, section: str, prompt: str | None = None) -> dict:
    indexed, text = section_text(link, section)
    return {
        "url": indexed["url"],
        "paper_id": indexed["paper_id"],
        "indexed_now": indexed["indexed_now"],
        "section": indexed["section_normalized"],
        "summary": _summarize_text(text, prompt=prompt),
    }


def summarize_paper(link: str, prompt: str | None = None) -> dict:
    sections = list_indexed_sections(link)
    summaries: list[dict] = []

    for section in sections:
        summaries.append(summarize_section(link, section, prompt=prompt))

    return {
        "url": summaries[0]["url"] if summaries else link,
        "paper_id": summaries[0]["paper_id"] if summaries else None,
        "sections_count": len(summaries),
        "sections": [
            {
                "section": summary["section"],
                "summary": summary["summary"],
            }
            for summary in summaries
        ],
    }
