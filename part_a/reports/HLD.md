# Part A - High-Level Design (HLD)

## Anchor

- **Domain:** synthetic Warehouse Execution System (WES) operations handbook.
- **Target users:** warehouse operations analysts and floor supervisors.
- **Scenario:** find a specific rule from operational PDFs and receive a brief answer with an exact filename and page citation.
- **Why retrieval:** procedures and tables are revised independently; retrieval keeps evidence traceable and avoids training a model on the corpus.
- **Data handling:** the generated corpus is synthetic and contains no customer, employee, or company records.

## Architecture

```mermaid
flowchart LR
  subgraph ingest [Ingestion path]
    PDFs[110 PDF documents] --> Text[PDF text extraction]
    PDFs --> Tables[Table row normalization]
    Images[Embedded raster diagrams] --> OCR[Tesseract OCR]
    Text --> Elements[Elements with page and ontology metadata]
    Tables --> Elements
    OCR --> Elements
    Elements --> Chunks[Chunk and overlap]
    Chunks --> Embed[TF-IDF vectors]
    Embed --> Store[(Cosine similarity store)]
  end
  subgraph query [Query path]
    User[User question] --> Guards[Input checks and length limit]
    Guards --> Memory[Follow-up handling]
    Memory --> Retrieve[Hybrid retrieval with modality hints]
    Store --> Retrieve
    Retrieve --> Prompt[Jinja2 prompt and ontology]
    Prompt --> Model[Ollama Qwen or mock smoke backend]
    Model --> Output[Exact citation and evidence checks]
    Output --> Answer[Answer or refusal]
  end
```

## Constraint-to-design mapping

| Requirement | Design decision and evidence |
|---|---|
| FR1 - at least 100 PDFs/PPTs | Seeded builder emits 110 unique files (PDF + PPTX mix); inventory records format, page, table, and image counts. |
| FR2 - searchable text, tables, images | `pypdf` extracts body text; table rows become named key/value records; raster diagrams are OCRed with Tesseract. Modality is retained on each chunk. |
| FR3 - P95 query latency under 90 seconds | E5 records P50/P95 over the golden questions. Mock timing is smoke-test timing only; use the Ollama run for model latency. |
| FR4 - guardrail overhead under 6 seconds | E9 compares paired guarded and unguarded query runs and records input guardrail tests. |
| FR5 - self-improving prompt | E8 applies three policy iterations on the development split and scores the best prompt on a held-out split. Requires Ollama; mock mode records this experiment as skipped. |
| NFR1 - consistency | E5 repeats every golden query five times and records answer and retrieval consistency. |
| NFR2 - token efficiency | E6 compares the same whitespace-token proxy for full-corpus and top-k evidence. Ollama input counts are also recorded per query. |

## Query flow

Input checks block prompt-injection phrases, personal-data patterns, out-of-scope requests, and queries longer than 2,000 characters. A follow-up rewrite only reuses the prior question when the new question is too short to stand alone. Retrieval combines TF-IDF cosine similarity, term overlap, document-id matching, and small modality boosts for table or diagram language. The rendered prompt includes the ontology fields and retrieved evidence. The output guard verifies that a cited page is among the retrieved pages and that answer terms overlap the cited evidence. Unsupported output is replaced with a refusal.
