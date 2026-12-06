# Part A - Lessons learned

## Group reflection

- A reproducible synthetic corpus let us exercise ingestion, citation, and retrieval behavior before using any operational documents. Its results should not be treated as evidence of performance on a real warehouse corpus.
- Mixing PDF and PPTX in the same inventory satisfies the brief’s document-type expectation while keeping golden-set PDF sources stable.
- Page-level text extraction is insufficient for raster diagrams. The ingestion pipeline OCRs a linked raster image, and the OCR output is retained as an image-modality chunk with the source page.
- Exact page and modality checks exposed cases that a filename-only retrieval metric would have counted as successful.
- A mock answer backend is useful for integration checks, but it cannot support claims about prompt quality. E7 and E8 require the configured Ollama Qwen model.
- Small paired latency differences are noisy. Report model latency from the Ollama run and state the hardware, model, and generation settings.

## Individual lessons

| Member | Recorded workstream | Individual lesson |
|---|---|---|
| Anil Kumar Reddy K | Corpus, ingestion, evaluation support | Reproducible synthetic documents made OCR and modality checks testable early; inventory counts must be regenerated after any corpus change before claiming FR1 coverage. |
| Nisha Palanisamy | Prompting, guardrails, demonstration | Guardrails must be measured as paired overhead, not only refusal demos; prompt ablation only counts when the backend consumes the prompt text (Ollama Qwen), not mock extraction. |
| Venkata Srinivasa Rao Tunuguntla | Retrieval architecture, pipeline | Exact page-and-modality recall exposed text-only baseline gaps that filename-only metrics would hide; mock latency must stay separated from Qwen P50/P95 in the report. |
