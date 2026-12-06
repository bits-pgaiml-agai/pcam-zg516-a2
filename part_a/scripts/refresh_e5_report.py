from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("LLM_BACKEND", "ollama")
os.environ.setdefault("OLLAMA_MODEL", "qwen2.5:1.5b-instruct")
os.environ.setdefault("N_GOLDEN_CONSISTENCY_RUNS", "3")

from src.config import EVIDENCE_DIR, N_GOLDEN_CONSISTENCY_RUNS  # noqa: E402
from src.evaluate import failure_analysis, llm_as_judge_proxy, run_golden_eval  # noqa: E402
from src.pipeline import RetrievalPipeline  # noqa: E402
from src.vector_store import VectorStore  # noqa: E402


def main() -> None:
    pipe = RetrievalPipeline(VectorStore.load())
    summary = run_golden_eval(pipe, runs_for_consistency=N_GOLDEN_CONSISTENCY_RUNS)
    print(summary)
    print(llm_as_judge_proxy())
    print(failure_analysis()[:5])
    checklist = json.loads((EVIDENCE_DIR / "E10_integration_checklist.json").read_text(encoding="utf-8"))
    checklist["E5"] = True
    checklist["backend"] = "ollama"
    (EVIDENCE_DIR / "E10_integration_checklist.json").write_text(
        json.dumps(checklist, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
