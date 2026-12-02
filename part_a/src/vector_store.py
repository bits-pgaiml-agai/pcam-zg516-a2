from __future__ import annotations

import pickle
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .chunking import Chunk
from .config import INDEX_DIR, TOP_K
from .embeddings import TfidfEmbedder


@dataclass
class Hit:
    chunk: Chunk
    score: float


def _terms(text: str) -> set[str]:
    return {t.lower() for t in re.findall(r"[A-Za-z0-9_+%-]+", text) if len(t) > 2}


class VectorStore:
    def __init__(self, embedder: TfidfEmbedder, chunks: list[Chunk]) -> None:
        self.embedder = embedder
        self.chunks = chunks
        self.matrix = embedder.matrix
        self._chunk_terms = [_terms(c.text) | _terms(c.source) | _terms(c.doc_id) for c in chunks]

    @classmethod
    def load(cls, index_dir: Path | None = None) -> "VectorStore":
        index_dir = index_dir or INDEX_DIR
        embedder = TfidfEmbedder.load(index_dir / "tfidf.pkl")
        with (index_dir / "chunks.pkl").open("rb") as f:
            chunks = pickle.load(f)
        return cls(embedder, chunks)

    def search(
        self,
        query: str,
        top_k: int = TOP_K,
        modality: str | None = None,
        topic: str | None = None,
        multimodal: bool = True,
    ) -> list[Hit]:
        q = self.embedder.transform([query])
        dense = (self.matrix @ q.T).toarray().ravel()
        q_terms = _terms(query)
        q_low = query.lower()
        requested_doc = re.search(r"\bWES-[A-Z]{3}-\d{3}\b", query, flags=re.IGNORECASE)
        requested_doc_id = requested_doc.group(0).upper() if requested_doc else None
        prefer_image = any(token in q_low for token in ("diagram", "figure", "image", "callout", "flow chart"))
        prefer_table = any(
            token in q_low
            for token in ("table", "lane", "sku-", "priority", "reservation", "actual", "target", "sla_sec", "cubbies")
        )
        scores = np.zeros_like(dense)
        for i, cterms in enumerate(self._chunk_terms):
            if not q_terms:
                kw = 0.0
            else:
                kw = len(q_terms & cterms) / len(q_terms)
            scores[i] = 0.65 * float(dense[i]) + 0.35 * kw
            if requested_doc_id and self.chunks[i].doc_id.upper() == requested_doc_id:
                scores[i] += 2.0
            if multimodal and prefer_image and self.chunks[i].modality == "image":
                scores[i] += 0.22
            if multimodal and prefer_table and self.chunks[i].modality == "table":
                scores[i] += 0.14

        order = np.argsort(-scores)
        hits: list[Hit] = []
        for idx in order:
            ch = self.chunks[idx]
            if modality and ch.modality != modality:
                continue
            if topic and ch.topic != topic:
                continue
            if not multimodal and ch.modality != "text":
                continue
            hits.append(Hit(chunk=ch, score=float(scores[idx])))
            if len(hits) >= top_k:
                break
        return hits
