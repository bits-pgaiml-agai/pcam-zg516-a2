# Part A – Lessons learned (Group 15)

| Member | BITS ID | Workstream | Lesson |
|--------|---------|------------|--------|
| Anil Kumar Reddy K | 2025paml538 | Corpus, ingestion, evaluation support | Reproducible synthetic documents made OCR and modality checks testable early; inventory counts must be regenerated after any corpus change before claiming FR1 coverage. |
| Nisha Palanisamy | 2025paml603 | Prompting, guardrails, demonstration | Guardrails must be measured as paired overhead, not only refusal demos; prompt ablation only counts when the backend consumes the prompt text (Ollama Qwen), not mock extraction. |
| Venkata Srinivasa Rao Tunuguntla | 2025paml586 | Retrieval architecture, pipeline | Exact page-and-modality recall exposed text-only baseline gaps that filename-only metrics would hide; mock latency must stay separated from Qwen P50/P95 in the report. |

## Shared takeaways

1. Citation contracts (source / page / modality) must be first-class in both retrieval and generation evaluation.
2. Mock backends are for pipeline smoke tests only; prompt-quality claims require a real LLM backend.
3. Synthetic corpora are acceptable when documented as `public_synthetic` and reproducible (seed 42).
