from __future__ import annotations

import os
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient
from qdrant_client import models


QDRANT_URL = "https://3725154c-da83-4105-a051-18836129e126.sa-east-1-0.aws.cloud.qdrant.io:6333"
COLLECTION_NAME = "paper_chunks"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def get_client() -> QdrantClient:
    api_key = os.getenv("QDRANT_API_KEY")
    if not api_key:
        raise RuntimeError("QDRANT_API_KEY is not set")

    client = QdrantClient(url=QDRANT_URL, api_key=api_key)
    client.set_model(EMBEDDING_MODEL)
    return client


def point_id_for_chunk(chunk_id: str) -> str:
    return str(uuid5(NAMESPACE_URL, chunk_id))


def add_chunks(chunks: list[dict]) -> int:
    if not chunks:
        return 0

    client = get_client()
    client.add(
        collection_name=COLLECTION_NAME,
        documents=[chunk["text"] for chunk in chunks],
        metadata=[
            {
                "paper_id": chunk["paper_id"],
                "chunk_id": chunk["chunk_id"],
                "section_normalized": chunk["section_normalized"],
                "chunk_index": chunk["chunk_index"],
                "source_link": chunk["source_link"],
            }
            for chunk in chunks
        ],
        ids=[point_id_for_chunk(chunk["chunk_id"]) for chunk in chunks],
    )
    return len(chunks)


def paper_filter(
    *,
    paper_id: str | None = None,
    source_link: str | None = None,
    section_normalized: str | None = None,
) -> models.Filter | None:
    conditions: list[models.FieldCondition] = []
    if paper_id:
        conditions.append(
            models.FieldCondition(
                key="paper_id",
                match=models.MatchValue(value=paper_id),
            )
        )
    if source_link:
        conditions.append(
            models.FieldCondition(
                key="source_link",
                match=models.MatchValue(value=source_link),
            )
        )
    if section_normalized:
        conditions.append(
            models.FieldCondition(
                key="section_normalized",
                match=models.MatchValue(value=section_normalized),
            )
        )

    if not conditions:
        return None
    return models.Filter(must=conditions)


def paper_exists(*, paper_id: str | None = None, source_link: str | None = None) -> bool:
    client = get_client()
    try:
        points, _ = client.scroll(
            collection_name=COLLECTION_NAME,
            scroll_filter=paper_filter(paper_id=paper_id, source_link=source_link),
            limit=1,
            with_payload=False,
            with_vectors=False,
        )
    except Exception:
        return False
    return bool(points)


def fetch_chunks(
    *,
    paper_id: str | None = None,
    source_link: str | None = None,
    section_normalized: str | None = None,
    limit: int = 1000,
) -> list[dict]:
    client = get_client()
    points, _ = client.scroll(
        collection_name=COLLECTION_NAME,
        scroll_filter=paper_filter(
            paper_id=paper_id,
            source_link=source_link,
            section_normalized=section_normalized,
        ),
        limit=limit,
        with_payload=True,
        with_vectors=False,
    )
    payloads = [point.payload or {} for point in points]
    return sorted(payloads, key=lambda payload: payload.get("chunk_index", 0))


def semantic_search_chunks(
    query: str,
    *,
    paper_id: str | None = None,
    source_link: str | None = None,
    limit: int = 5,
) -> list[dict]:
    client = get_client()
    responses = client.query(
        collection_name=COLLECTION_NAME,
        query_text=query,
        query_filter=paper_filter(paper_id=paper_id, source_link=source_link),
        limit=limit,
    )
    return [
        {
            "score": response.score,
            "paper_id": response.metadata.get("paper_id"),
            "chunk_id": response.metadata.get("chunk_id"),
            "chunk_index": response.metadata.get("chunk_index"),
            "section_normalized": response.metadata.get("section_normalized"),
            "source_link": response.metadata.get("source_link"),
            "text": response.document,
        }
        for response in responses
    ]
