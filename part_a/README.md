# Part A - Multimodal Document Retrieval (Group 15)

This project builds a local retrieval system over a deterministic synthetic Warehouse Execution System (WES) handbook. The corpus contains 110 unique PDFs, extracted text, pipe-delimited table rows, and raster workflow diagrams that are indexed with Tesseract OCR. No company, customer, or personal data is included.

## Requirements

- Python 3.10 or later
- Python dependencies in `requirements.txt`
- Tesseract OCR on `PATH` for image-diagram ingestion
- Optional: Ollama and the `qwen2.5:1.5b-instruct` model for the prompt ablation and self-improvement experiments

On macOS, install OCR with `brew install tesseract`. On Colab/Linux, install `tesseract-ocr` with the system package manager.

## Build and run

```bash
cd part_a
python -m pip install -r requirements.txt
python scripts/build_golden_set.py
python scripts/run_part_a.py
python -m unittest discover -s tests -v
```

The corpus builder emits 110 seeded documents: PDF for golden-set sources and a PPTX subset for brief compliance. The default `LLM_BACKEND=mock` run is a deterministic smoke test for ingestion, retrieval, citations, guardrails, memory, and metrics. It does not measure LLM answer quality. The E7 prompt ablation and E8 prompt optimization are explicitly marked `skipped` in mock mode.

For the model-backed experiments, start Ollama and pull the model first:

```bash
ollama pull qwen2.5:1.5b-instruct
export LLM_BACKEND=ollama
export OLLAMA_MODEL=qwen2.5:1.5b-instruct
python scripts/run_part_a.py
```

The Ollama run fails visibly if the service or model is unavailable; it never silently substitutes mock output. Run the same 36-case evaluation with the same model and settings before reporting E5, E7, or E8 results.

## Project map

- `src/` - PDF ingestion, OCR, chunking, TF-IDF retrieval, prompting, generation, memory, guardrails, and evaluation
- `data/corpus_synthetic/` - generated PDFs
- `data/corpus_images/` - raster diagrams embedded in PDFs and sent to OCR
- `data/corpus_inventory/` - document inventory, extracted elements, and chunk records
- `data/golden_set/golden_set.jsonl` - 36 source-labelled questions, balanced across text, table, and image
- `data/ontology/metadata_ontology.yaml` - metadata schema used during retrieval and prompt rendering
- `evidence/` - reproducible E1-E10 JSON results
- `reports/PartA_Technical_Report.pdf` - assignment report
- `notebooks/PartA_Multimodal_Retrieval.ipynb` - executable walkthrough

## Evidence interpretation

E5 reports exact source, page, and modality retrieval; answer token F1; and citation checks. The citation support rule is a lexical proxy, not a semantic judge. Whitespace counts are used only for the like-for-like naive-versus-top-k token estimate. Model-specific token totals come from Ollama's reported counts.

Mock-mode latency is local pipeline latency and must not be presented as Qwen inference latency. The report labels all mock-mode results and leaves the model-backed prompt measurements pending until the Ollama run is completed.
