# Part A - Lessons learned

## Group reflection

- A reproducible synthetic corpus let us exercise ingestion, citation, and retrieval behavior before using any operational documents. Its results should not be treated as evidence of performance on a real warehouse corpus.
- Page-level text extraction is insufficient for raster diagrams. The ingestion pipeline now OCRs a linked raster image, and the OCR output is retained as an image-modality chunk with the source page.
- Exact page and modality checks exposed cases that a filename-only retrieval metric would have counted as successful.
- A mock answer backend is useful for integration checks, but it cannot support claims about prompt quality. E7 and E8 are skipped in mock mode and require a run with the configured Ollama model.
- Small paired latency differences are noisy. Report model latency from the actual model run and state the hardware, model, and generation settings.

## Individual lessons - member confirmation required

The following role allocation is copied from `TEAM.md`. Each member must confirm the contribution description and add a personal lesson before the group submits the final statement.

| Member | Recorded workstream | Individual lesson |
|---|---|---|
| Anil Kumar Reddy K | Corpus, ingestion, evaluation support | Member to provide and confirm. |
| Nisha Palanisamy | Prompting, guardrails, demonstration | Member to provide and confirm. |
| Venkata Srinivasa Rao Tunuguntla | Retrieval architecture, pipeline | Member to provide and confirm. |
