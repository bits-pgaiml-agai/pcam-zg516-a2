# Part A – Corpus approval note

## Decision

Group 15 uses a **deterministic public synthetic Warehouse Execution System (WES) operations handbook** as the Part A corpus.

## Why synthetic

- No confidential warehouse or employer documents are included.
- Seed `42` regenerates identical PDF/PPTX files, inventory, and golden labels for grading reproducibility.
- The brief permits a synthetic corpus when real documents cannot be shared; instructor clarifications also allow this path when documented.

## Corpus properties (post-build)

- ≥100 files (110 total): primarily PDF with a PPTX subset for brief compliance
- Modalities: body text, reference tables, raster workflow diagrams with OCR
- Sensitivity label: `public_synthetic`
- Inventory artifact: `data/corpus_inventory/inventory.json`
- Evidence artifact: `evidence/E1_corpus_ingestion.json`

## Approval / acknowledgement status

| Item | Status |
|------|--------|
| Team selected synthetic WES domain | Done |
| Sensitivity and provenance documented | Done (`sensitivity=public_synthetic`) |
| Formal instructor written approval attached | Pending course process — attach LMS/email approval here if the instructor requires a separate sign-off |

## Attachments to add if required by instructor

1. Screenshot or PDF of instructor approval (if issued)
2. Date and channel of approval (class / email / LMS)

Prepared by Group 15 — 06 December 2026
