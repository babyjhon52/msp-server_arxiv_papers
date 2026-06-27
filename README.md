# Paper Tools MCP Server

`paper-tools` is a FastMCP server for working with scientific papers, mostly
arXiv PDFs. It can search arXiv, parse PDFs to Markdown, index paper chunks into
Qdrant, summarize sections or whole papers, and run semantic search over indexed
chunks.

## Features

- Search arXiv papers and return titles, authors, and PDF links.
- Parse PDFs with Docling and save Markdown files.
- Chunk papers by Markdown sections and store chunks in Qdrant.
- Summarize one section or the whole paper with OpenAI.
- Run semantic search across all papers or within one paper by `link` or
  `paper_id`.
- Automatically index missing papers for section listing, summarization, and
  filtered semantic search.

## Requirements

- Python 3.11+
- `uv`
- Qdrant API key for indexing and search
- OpenAI API key for summarization

Environment variables:

```bash
export QDRANT_API_KEY="..."
export OPENAI_API_KEY="..."
export OPENAI_SUMMARY_MODEL="gpt-4.1-mini"  # optional
```

`OPENAI_SUMMARY_MODEL` is optional. If it is not set, the default from
`tools/summarization.py` is used.

## Install

```bash
uv sync
```

## Run

HTTP transport:

```bash
uv run python mcp_server.py --transport http --port 8000
```

stdio transport:

```bash
uv run python mcp_server.py --transport stdio
```

The server name is `paper-tools`.

## MCP Tools

### `search_papers(query, max_results=10)`

Searches arXiv and returns paper metadata.

Input:

```json
{
  "query": "water treatment",
  "max_results": 5
}
```

Returns:

```json
{
  "query": "water treatment",
  "count": 5,
  "papers": [
    {
      "title": "...",
      "authors": ["..."],
      "pdf_url": "https://arxiv.org/pdf/..."
    }
  ]
}
```

Use this first when discovering candidate papers.

### `load_paper(link)`

Parses a paper PDF and saves Markdown under `papers/*.md`.

Accepted links:

- `https://arxiv.org/abs/...`
- `https://arxiv.org/pdf/...`
- direct PDF URLs

Returns the normalized URL, `paper_id`, saved path, and size stats.

### `index_papers(links)`

Parses PDFs, saves Markdown under `parsed/*.md`, chunks paper sections, and
stores chunks in Qdrant.

Input:

```json
{
  "links": [
    "https://arxiv.org/pdf/2311.10579v1"
  ]
}
```

Returns:

```json
{
  "indexed": [
    {
      "url": "https://arxiv.org/pdf/2311.10579v1",
      "chunks_count": 47
    }
  ],
  "failed": []
}
```

### `list_paper_sections(link)`

Ensures the paper is indexed, then returns detected section names in order.
Use this before `summarize_section` when the exact section name is unknown.

### `summarize_section(link, section, prompt=None)`

Summarizes one selected paper section.

Behavior:

1. Normalize the paper link.
2. Check whether the paper exists in Qdrant.
3. If missing, call the same indexing path used by `index_papers`.
4. Read chunks for the requested normalized section.
5. Send the section text to the OpenAI summarization model.

`prompt` is optional and overrides the default summarization instruction.

### `summarize_paper(link, prompt=None)`

Summarizes the full paper section by section.

Behavior:

1. Ensure the paper is indexed.
2. Discover indexed sections.
3. Call the section summarization path for each section.
4. Return one summary per section.

### `semantic_search(query, link=None, paper_id=None, limit=5)`

Runs semantic search over Qdrant chunks.

Modes:

- Without `link` or `paper_id`: searches the whole collection.
- With `link`: ensures that paper is indexed, then filters by normalized
  `source_link` and `paper_id`.
- With `paper_id`: ensures that arXiv paper is indexed, then filters by
  `paper_id`.

Returns scored chunks with metadata:

```json
{
  "query": "pressure estimation",
  "filter": {
    "paper_id": "2311.10579v1",
    "link": "https://arxiv.org/pdf/2311.10579v1",
    "indexed_now": false
  },
  "count": 5,
  "results": [
    {
      "score": 0.78,
      "paper_id": "2311.10579v1",
      "chunk_id": "2311.10579v1_0001",
      "chunk_index": 0,
      "section_normalized": "introduction",
      "source_link": "https://arxiv.org/pdf/2311.10579v1",
      "text": "..."
    }
  ]
}
```

## Storage Layout

- `papers/*.md`: Markdown files explicitly saved through `load_paper`.
- `parsed/*.md`: Markdown files saved as part of indexing.
- Qdrant collection: `paper_chunks`.

Each Qdrant chunk payload contains:

- `paper_id`
- `chunk_id`
- `section_normalized`
- `chunk_index`
- `source_link`
- `document`
