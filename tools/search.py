from __future__ import annotations

import arxiv


def _to_arxiv_query(query: str) -> str:
    query = query.strip()
    if ":" in query or query.startswith('"'):
        return query
    return f'all:"{query}"'


def search_arxiv(query: str, max_results: int = 10) -> list[dict]:
    client = arxiv.Client()
    search = arxiv.Search(
        query=_to_arxiv_query(query),
        max_results=max_results,
        sort_by=arxiv.SortCriterion.Relevance,
    )

    papers: list[dict] = []
    for result in client.results(search):
        papers.append(
            {
                "title": result.title,
                "authors": [author.name for author in result.authors],
                "pdf_url": result.pdf_url,
            }
        )

    return papers


def main() -> None:
    papers = search_arxiv("point cloud segmentation", max_results=5)
    for paper in papers:
        print(paper["title"])
        print(paper["pdf_url"])
        print()


if __name__ == "__main__":
    main()
