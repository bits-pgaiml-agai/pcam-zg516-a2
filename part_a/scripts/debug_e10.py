from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("LLM_BACKEND", "ollama")

from src.generate import _answer_evidence_overlap, generate  # noqa: E402
from src.guardrails import check_output  # noqa: E402
from src.prompts import render_jinja2  # noqa: E402
from src.vector_store import VectorStore  # noqa: E402


def main() -> None:
    store = VectorStore.load()
    query = "What exception code is used for damaged cartons?"
    hits = store.search(query)
    evidence = "\n\n".join(
        f"[{hit.chunk.source} p.{hit.chunk.page}]\n{hit.chunk.text}" for hit in hits[:5]
    )
    prompt = render_jinja2(
        query,
        evidence,
        {"topic": "exceptions", "modality": "text", "document_type": "sop"},
    )
    gen = generate(prompt, hits, question=query)
    print("RAW:", repr(gen.answer))
    print("CITES:", gen.citations)
    for hit in hits[:5]:
        print(
            hit.chunk.source,
            round(_answer_evidence_overlap(gen.answer, hit.chunk.text), 3),
            hit.chunk.text[:90],
        )
    evidence_by_citation = {}
    for hit in hits:
        citation = f"{hit.chunk.source} p.{hit.chunk.page}"
        evidence_by_citation[citation] = (
            evidence_by_citation.get(citation, "") + " " + hit.chunk.text
        ).strip()
    result = check_output(
        gen.answer,
        gen.citations,
        valid_citations=[f"{hit.chunk.source} p.{hit.chunk.page}" for hit in hits],
        evidence_by_citation=evidence_by_citation,
    )
    print("guard", result.allowed, result.reason)


if __name__ == "__main__":
    main()
