import argparse
import re
from pathlib import Path
from urllib.parse import urlparse

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc import DocItemLabel


def normalize_pdf_source(source: str) -> tuple[str, str]:
    """Convert common arXiv abstract URLs to their PDF URLs."""
    parsed = urlparse(source)

    if parsed.netloc == "arxiv.org":
        if parsed.path.startswith("/abs/"):
            arxiv_id = parsed.path.removeprefix("/abs/")
            return f"https://arxiv.org/pdf/{arxiv_id}", arxiv_id
        if parsed.path.startswith("/pdf/"):
            arxiv_id = parsed.path.removeprefix("/pdf/")
            if arxiv_id.endswith(".pdf"):
                arxiv_id = arxiv_id[:-4]
            return source, arxiv_id

    arxiv_id = Path(parsed.path).stem or "paper"
    return source, arxiv_id


def output_path_for(source: str, output_dir: str | Path = "parsed") -> Path:
    parsed = urlparse(source)
    stem = Path(parsed.path).name or "paper"
    if stem.endswith(".pdf"):
        stem = stem[:-4]
    return Path(output_dir) / f"{stem}.md"


def papers_path_for(source: str) -> Path:
    return output_path_for(source, output_dir="papers")


def parse_pdf_to_markdown(
    source: str,
    out_path: bool | str | Path = False,
) -> str:
    source, _ = normalize_pdf_source(source)

    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = False
    pipeline_options.do_table_structure = False

    converter = DocumentConverter(format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
    })

    result = converter.convert(source)
    doc = result.document

    labels = set(DocItemLabel) - {DocItemLabel.TABLE}
    markdown = doc.export_to_markdown(
        escape_underscores=False,
        escape_html=False,
        labels=labels,
    )

    if out_path:
        path = output_path_for(source) if out_path is True else Path(out_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(markdown, encoding="utf-8")
    return markdown


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?",
                        default="https://arxiv.org/abs/2012.09164")
    args = parser.parse_args()

    markdown = parse_pdf_to_markdown(args.source, out_path=True)
    print(f"saved ({len(markdown.splitlines())} lines)")


if __name__ == "__main__":
    main()
