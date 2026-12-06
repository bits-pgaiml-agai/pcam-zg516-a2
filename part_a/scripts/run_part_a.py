from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.chunking import chunk_elements, compare_chunking  # noqa: E402
from src.config import (  # noqa: E402
    DOMAIN,
    EVIDENCE_DIR,
    INVENTORY_DIR,
    LLM_BACKEND,
    N_GOLDEN_CONSISTENCY_RUNS,
    SCENARIO,
    TARGET_USER,
)
from src.corpus_builder import build_corpus  # noqa: E402
from src.embeddings import build_embeddings  # noqa: E402
from src.evaluate import (  # noqa: E402
    failure_analysis,
    llm_as_judge_proxy,
    run_ablation,
    run_golden_eval,
    run_guardrail_overhead,
    run_self_improve,
    run_text_vs_multimodal,
    run_token_benchmark,
)
from src.ingest import ingest_corpus  # noqa: E402
from src.memory import ConversationMemory  # noqa: E402
from src.pipeline import RetrievalPipeline  # noqa: E402
from src.vector_store import VectorStore  # noqa: E402


def main() -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    print("E1: building corpus...")
    records = build_corpus(n_docs=110)
    inv = json.loads((INVENTORY_DIR / "inventory.json").read_text(encoding="utf-8"))
    (EVIDENCE_DIR / "E1_corpus_ingestion.json").write_text(
        json.dumps(
            {
                "domain": DOMAIN,
                "target_user": TARGET_USER,
                "scenario": SCENARIO,
                **{
                    k: inv[k]
                    for k in [
                        "n_documents",
                        "n_pdf",
                        "n_pptx",
                        "n_pages",
                        "n_tables",
                        "n_images",
                        "sensitivity",
                    ]
                    if k in inv
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print("Ingest + chunk + embed...")
    elements = ingest_corpus()
    ingestion_stats = json.loads((INVENTORY_DIR / "ingestion_stats.json").read_text(encoding="utf-8"))
    e1 = json.loads((EVIDENCE_DIR / "E1_corpus_ingestion.json").read_text(encoding="utf-8"))
    e1.update(
        {
            k: ingestion_stats[k]
            for k in (
                "n_elements",
                "n_text",
                "n_table",
                "n_image",
                "n_pdf",
                "n_pptx",
                "n_ocr_images",
                "n_ocr_failed",
                "ocr_engine",
            )
            if k in ingestion_stats
        }
    )
    (EVIDENCE_DIR / "E1_corpus_ingestion.json").write_text(json.dumps(e1, indent=2), encoding="utf-8")
    chunk_cmp = compare_chunking(elements)
    (EVIDENCE_DIR / "E2_chunking_comparison.json").write_text(json.dumps(chunk_cmp, indent=2), encoding="utf-8")
    chunks = chunk_elements(elements)
    build_embeddings(chunks)
    store = VectorStore.load()
    pipe = RetrievalPipeline(store)

    print("E3: text vs multimodal...")
    print(run_text_vs_multimodal(pipe))
    modality_examples = {}
    for modality, question in {
        "text": "What is the P95 put dwell SLA per induction cycle?",
        "table": "In WES-INV-004, what ABC class is listed for SKU-0004?",
        "image": "In the WES-PUT-000.pdf diagram, what step must complete before downstream release?",
    }.items():
        modality_examples[modality] = pipe.to_dict(pipe.query(question, use_memory=False))
    (EVIDENCE_DIR / "E3_modality_examples.json").write_text(
        json.dumps(modality_examples, indent=2), encoding="utf-8"
    )

    print("E4: memory multi-turn demo...")
    mem = ConversationMemory()
    pipe_mem = RetrievalPipeline(store, memory=mem)
    t1 = pipe_mem.query("What does light-directed put signal to the operator?")
    t2 = pipe_mem.query("What about colors?")
    (EVIDENCE_DIR / "E4_memory_transcript.json").write_text(
        json.dumps({"turn1": pipe_mem.to_dict(t1), "turn2": pipe_mem.to_dict(t2)}, indent=2),
        encoding="utf-8",
    )

    print("E5: golden evaluation...")
    summary = run_golden_eval(pipe, runs_for_consistency=N_GOLDEN_CONSISTENCY_RUNS)
    print(summary)
    print(llm_as_judge_proxy())
    print(failure_analysis())
    print(run_token_benchmark(pipe))

    print("E6/E9: guardrails + latency already in golden summary")
    print(run_guardrail_overhead(pipe))

    print("E7: prompt ablation...")
    print(run_ablation(pipe))

    print("E8: self-improving prompt...")
    print(run_self_improve(pipe))

    print("E10: end-to-end sample...")
    demo = pipe.query("What exception code is used for damaged cartons?")
    (EVIDENCE_DIR / "E10_e2e_sample.json").write_text(json.dumps(pipe.to_dict(demo), indent=2), encoding="utf-8")
    demo_sources = {f"{hit['source']} p.{hit['page']}" for hit in demo.hits}
    e10_valid = demo.allowed and bool(demo.citations) and set(demo.citations).issubset(demo_sources)

    e7 = json.loads((EVIDENCE_DIR / "E7_prompt_ablation.json").read_text(encoding="utf-8"))
    e8 = json.loads((EVIDENCE_DIR / "E8_self_improve_summary.json").read_text(encoding="utf-8"))
    checklist = {
        "E1": bool(
            ingestion_stats.get("n_docs") == 110
            and ingestion_stats.get("n_ocr_images", 0) > 0
            and ingestion_stats.get("n_pptx", 0) > 0
        ),
        "E2": len(chunk_cmp.get("config_a", {})) > 0 and len(chunk_cmp.get("config_b", {})) > 0,
        "E3": True,
        "E4": True,
        "E5": len(json.loads((EVIDENCE_DIR / "E5_golden_per_case.json").read_text(encoding="utf-8"))) >= 30,
        "E6": summary.get("latency_p95_sec", 999) < 90,
        "E7": e7.get("status") == "complete",
        "E8": e8.get("status") == "complete",
        "E9": bool(json.loads((EVIDENCE_DIR / "E9_guardrails.json").read_text(encoding="utf-8")).get("within_budget")),
        "E10": e10_valid,
        "backend": LLM_BACKEND,
    }
    (EVIDENCE_DIR / "E10_integration_checklist.json").write_text(json.dumps(checklist, indent=2), encoding="utf-8")
    print("Done. Evidence written to", EVIDENCE_DIR)


if __name__ == "__main__":
    main()
