from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("LLM_BACKEND", "ollama")
os.environ.setdefault("OLLAMA_MODEL", "qwen2.5:1.5b-instruct")

from src.config import EVIDENCE_DIR  # noqa: E402
from src.pipeline import RetrievalPipeline  # noqa: E402
from src.vector_store import VectorStore  # noqa: E402


def main() -> None:
    pipe = RetrievalPipeline(VectorStore.load())
    demo = pipe.query("What exception code is used for damaged cartons?")
    (EVIDENCE_DIR / "E10_e2e_sample.json").write_text(
        json.dumps(pipe.to_dict(demo), indent=2), encoding="utf-8"
    )
    demo_sources = {f"{hit['source']} p.{hit['page']}" for hit in demo.hits}
    e10_valid = demo.allowed and bool(demo.citations) and set(demo.citations).issubset(demo_sources)
    print("allowed", demo.allowed, "reason", demo.refusal_reason)
    print("answer", demo.answer[:240])
    print("citations", demo.citations)
    print("e10_valid", e10_valid)
    checklist = json.loads((EVIDENCE_DIR / "E10_integration_checklist.json").read_text(encoding="utf-8"))
    checklist["E10"] = e10_valid
    (EVIDENCE_DIR / "E10_integration_checklist.json").write_text(
        json.dumps(checklist, indent=2), encoding="utf-8"
    )
    print(checklist)


if __name__ == "__main__":
    main()
