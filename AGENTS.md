# Paper Tools

This repository provides an MCP server named `paper-tools` for working with
scientific papers, primarily arXiv PDFs. Prefer the MCP tools over ad hoc
terminal scripts when the user asks to find, parse, index, summarize, or search
papers.

## Tool Selection

- Use `mcp__paper_tools.search_papers(query, max_results=10)` first when the
  user asks to find papers, articles, arXiv papers, PDFs, literature reviews,
  related work, or papers on a topic.
- Use `mcp__paper_tools.load_paper(link)` when the user wants to download,
  parse, or save a paper as Markdown under `papers/*.md`.
- Use `mcp__paper_tools.index_papers(links)` when the user wants papers prepared
  for retrieval, RAG, semantic search, or later question answering.
- Use `mcp__paper_tools.list_paper_sections(link)` before section summarization
  when the user has not named an exact chapter/section.
- Use `mcp__paper_tools.summarize_section(link, section, prompt=None)` when the
  user asks for a summary of one chapter/section.
- Use `mcp__paper_tools.summarize_paper(link, prompt=None)` when the user asks
  for a whole-paper summary.
- Use `mcp__paper_tools.semantic_search(query, link=None, paper_id=None,
  limit=5)` when the user asks to search within indexed paper content. Provide
  `link` or `paper_id` to restrict search to one paper.

## Behavior Notes

- arXiv `/abs/...` and `/pdf/...` links are accepted. Abstract links are
  normalized to PDF links internally.
- `index_papers`, `list_paper_sections`, `summarize_section`,
  `summarize_paper`, and filtered `semantic_search` use Qdrant.
- Section and whole-paper summarization automatically index the paper if it is
  missing from Qdrant.
- Filtered semantic search also automatically indexes the paper if it is
  missing from Qdrant.
- Parsed files from indexing are saved under `parsed/*.md`; explicit paper
  loading saves files under `papers/*.md`.