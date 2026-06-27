from __future__ import annotations

import argparse
import json

from fastmcp import FastMCP

from tools.indexing import index_papers as index_paper_links
from tools.papers import ensure_paper_indexed, list_indexed_sections, load_paper_markdown
from tools.search import search_arxiv
from tools.summarization import summarize_paper as summarize_paper_link
from tools.summarization import summarize_section as summarize_paper_section
from utils.qdrant_db import semantic_search_chunks


mcp = FastMCP("paper-tools")


@mcp.tool
def search_papers(query: str, max_results: int = 10) -> str:
    """
    Search scientific papers on arXiv and return concise metadata

    Use this tool when the user asks to find papers, related work, arXiv
    articles, literature on a topic, or candidate PDFs for a research question.
    The query may be plain natural language, for example
    "point cloud segmentation", or an arXiv fielded query such as
    "cat:cs.CV AND all:PointNet".

    Args:
        query: Plain-text or arXiv-compatible search query.
        max_results: Maximum number of papers to return. Keep this small for
            quick exploration and increase it for broader literature scans.

    Returns:
        Pretty-printed JSON with the original query, result count, and a
        "papers" list. Each paper contains title, authors, and pdf_url. The
        returned pdf_url can be passed directly to index_papers.

    Notes:
        This tool only searches arXiv. It does not download PDFs, parse text,
        extract formulas, or add anything to the vector database.
    """
    papers = search_arxiv(query=query, max_results=max_results)
    return json.dumps(
        {
            "query": query,
            "count": len(papers),
            "papers": papers,
        },
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool
def index_papers(links: list[str]) -> str:
    """
    Parse paper PDFs, split them into Markdown chunks, and add those
    chunks to the configured Qdrant collection.

    Use this tool after search_papers when the user wants the selected papers
    prepared for semantic retrieval, RAG, or later question answering. Links may
    be arXiv /abs URLs or direct /pdf URLs; arXiv abstract URLs are normalized
    to PDFs by the parser. Parsed Markdown files are saved locally under
    parsed/ before chunking.

    Args:
        links: List of paper links to index. Prefer arXiv PDF URLs from
            search_papers, but arXiv abs URLs are also accepted.

    Returns:
        Pretty-printed JSON with two lists:
        - indexed: successfully parsed/indexed links with local markdown path
          and number of chunks inserted.
        - failed: links that failed with an error message.

    Requirements:
        QDRANT_API_KEY must be set in the environment. Network access is needed
        to fetch papers and to write vectors to Qdrant.

    """
    result = index_paper_links(links)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool
def load_paper(link: str) -> str:
    """
    Download/parse a paper PDF and save its Markdown under papers/*.md.

    Args:
        link: arXiv /abs URL, arXiv /pdf URL, or direct PDF URL.

    Returns:
        Pretty-printed JSON with normalized URL, paper_id, local Markdown path,
        and basic size statistics.
    """
    result = load_paper_markdown(link)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool
def list_paper_sections(link: str) -> str:
    """
    Ensure a paper is indexed and list its detected Markdown sections.

    Args:
        link: arXiv /abs URL, arXiv /pdf URL, or direct PDF URL.

    Returns:
        Pretty-printed JSON with the normalized paper metadata and ordered
        section names available for summarize_paper_section.
    """
    indexed = ensure_paper_indexed(link=link)
    sections = list_indexed_sections(link)
    return json.dumps(
        {
            "url": indexed["url"],
            "paper_id": indexed["paper_id"],
            "indexed_now": indexed["indexed_now"],
            "sections": sections,
        },
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool
def summarize_section(link: str, section: str, prompt: str | None = None) -> str:
    """
    Summarize one selected section of a paper.

    The tool first checks whether the paper is already present in Qdrant. If it
    is missing, it calls index_papers for this paper, then reads chunks from the
    requested section and sends them to the summarization model.

    Args:
        link: arXiv /abs URL, arXiv /pdf URL, or direct PDF URL.
        section: Section/chapter name, for example "introduction" or "methods".
        prompt: Optional custom summarization instruction.

    Returns:
        Pretty-printed JSON with paper metadata, selected section, and summary.
    """
    result = summarize_paper_section(link, section, prompt=prompt)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool
def summarize_paper(link: str, prompt: str | None = None) -> str:
    """
    Summarize a full paper section by section.

    The tool ensures the paper is indexed, discovers all indexed sections, and
    summarizes each section using the same section summarization path.

    Args:
        link: arXiv /abs URL, arXiv /pdf URL, or direct PDF URL.
        prompt: Optional custom summarization instruction applied to each
            section.

    Returns:
        Pretty-printed JSON with one summary per detected section.
    """
    result = summarize_paper_link(link, prompt=prompt)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool
def semantic_search(
    query: str,
    link: str | None = None,
    paper_id: str | None = None,
    limit: int = 5,
) -> str:
    """
    Search indexed paper chunks semantically, optionally filtered to one paper.

    If link or paper_id is provided, the tool checks whether that paper exists
    in Qdrant. Missing papers are indexed automatically before searching. If no
    filter is provided, the search runs across the whole collection.

    Args:
        query: Natural-language search query.
        link: Optional arXiv /abs URL, arXiv /pdf URL, or direct PDF URL.
        paper_id: Optional paper id. For arXiv papers this is the arXiv id.
        limit: Maximum number of chunks to return.

    Returns:
        Pretty-printed JSON with scored chunks and their metadata.
    """
    indexed = None
    source_link = None
    if link or paper_id:
        indexed = ensure_paper_indexed(link=link, paper_id=paper_id)
        paper_id = indexed["paper_id"]
        source_link = indexed["url"] if link else None

    results = semantic_search_chunks(
        query,
        paper_id=paper_id,
        source_link=source_link,
        limit=limit,
    )
    return json.dumps(
        {
            "query": query,
            "filter": {
                "paper_id": paper_id,
                "link": source_link or link,
                "indexed_now": indexed["indexed_now"] if indexed else None,
            },
            "count": len(results),
            "results": results,
        },
        ensure_ascii=False,
        indent=2,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run paper tools MCP server.")
    parser.add_argument(
        "--transport", choices=["stdio", "http"], default="http")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport="http", port=args.port)


if __name__ == "__main__":
    main()
