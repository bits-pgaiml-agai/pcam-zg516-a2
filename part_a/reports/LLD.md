# Part A - Low-Level Design (LLD)

## Modules and interfaces

| Module | Interface | Responsibility |
|---|---|---|
| `corpus_builder.py` | `build_corpus(n_docs=110)` | Seeded PDF/PPTX and raster-diagram creation; inventories document, format, page, table, and image totals. |
| `ingest.py` | `ingest_corpus()` | Extracts PDF and PPTX text, converts table rows to key/value text, invokes Tesseract for linked raster diagrams, and emits modality-tagged elements. |
| `chunking.py` | `chunk_elements(elements, size, overlap)` | Creates page-preserving chunks; uses distinct chunk IDs for separate elements on the same page. |
| `embeddings.py` | `build_embeddings(chunks)` | Fits and persists a TF-IDF vectorizer and sparse matrix. |
| `vector_store.py` | `VectorStore.search(query, top_k, modality, topic, multimodal)` | Scores cosine similarity and query-term overlap; applies document-id and modality hints. |
| `memory.py` | `ConversationMemory.rewrite_followup(query)` | Stores a short turn window and adds context only to short follow-ups. |
| `prompts.py` | `PROMPT_VARIANTS` | Renders zero-shot, f-string, three-shot, Jinja2, and ReAct prompts. A supplied system policy is passed through all variants. |
| `generate.py` | `generate(prompt, hits, backend, question)` | Calls Ollama or the deterministic extractive mock. The mock is a pipeline smoke backend; it does not evaluate prompt quality. |
| `guardrails.py` | `check_input`, `check_output` | Blocks injection, PII patterns, out-of-scope requests, oversized questions, invalid citations, and unsupported answer text. |
| `pipeline.py` | `RetrievalPipeline.query(...)` | Orchestrates validation, memory, retrieval, prompt rendering, generation, citation checks, and response construction. |
| `evaluate.py` | `run_golden_eval`, `run_ablation`, `run_self_improve` | Produces source/page/modality-aware metrics and marks model-dependent runs skipped when mock mode is selected. |

## Chunk metadata

```json
{
  "chunk_id": "WES-PUT-000-p2-image-443-0",
  "doc_id": "WES-PUT-000",
  "source": "WES-PUT-000.pdf",
  "page": 2,
  "modality": "image",
  "document_type": "sop",
  "topic": "put_wall",
  "section": "diagram_ocr",
  "text": "Diagram callout: step 1 must complete before downstream release.",
  "sensitivity": "public_synthetic"
}
```

## Query sequence

```mermaid
sequenceDiagram
  participant U as User
  participant P as Pipeline
  participant G as Guardrails
  participant M as Memory
  participant V as VectorStore
  participant L as Generator
  U->>P: Submit question
  P->>G: Check input
  alt blocked
    G-->>U: Refusal with reason
  else allowed
    P->>M: Rewrite short follow-up
    P->>V: Search chunks
    V-->>P: Ranked evidence with source, page, modality
    P->>L: Render prompt and generate
    L-->>P: Answer and citations
    P->>G: Validate citation page and evidence overlap
    G-->>U: Grounded answer or refusal
  end
```

## Error handling

- Missing corpus or vector index: rerun `scripts/run_part_a.py` to rebuild generated files.
- Tesseract missing or an OCR call failing: ingestion records `n_ocr_failed`; E1 must be checked before claiming image coverage.
- No retrieval hits: return an insufficient-evidence refusal without inventing a citation.
- Ollama unavailable or model missing: fail visibly. Do not silently substitute mock output for a reported model experiment.
- Citation missing, page not retrieved, or answer text unsupported by cited-page text: refuse with the guardrail reason.

## Limitations

The corpus is synthetic and intentionally small per document. TF-IDF is a lexical baseline rather than a learned semantic embedding model. The lexical support guard is an auditable heuristic, not a semantic entailment model. Model-backed quality and prompt results must be generated with the declared Ollama model before they are reported as LLM results.
