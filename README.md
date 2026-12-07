# pcam-zg516-a2

**BITS Pilani WILP · PGAIML · PCAM\* ZG516 Applied Generative AI**  
**Group Major Project / Assignment-2 · Group 15**

| Part | Title | Mode | Marks | Status |
|------|-------|------|-------|--------|
| **A** | Multimodal Document Retrieval System | Group | 12 | Implementation and smoke evaluation complete; Qwen prompt experiments need an Ollama run |
| **B** | Versioned Prompt Registry + model migration | Individual | 8 | 3 member packages under `part_b/members/` |
| | **Total** | | **20** | |

Deadline: **30 November 2026**

- Assignment brief: [docs/PCAM_ZG516_Group_Major_Project_Assignment_2_Complete.pdf](docs/PCAM_ZG516_Group_Major_Project_Assignment_2_Complete.pdf)
- Instructor clarifications: [docs/INSTRUCTOR_CLARIFICATIONS.md](docs/INSTRUCTOR_CLARIFICATIONS.md)

---

## Part A — quick start

```bash
cd part_a
pip install -r requirements.txt
python scripts/build_golden_set.py
python scripts/run_part_a.py
```

Details: [part_a/README.md](part_a/README.md)

**Domain:** synthetic Warehouse Execution (WES) operations handbook (110 unique PDFs, text + tables + raster diagrams with OCR). Non-confidential.

Part A report: [part_a/reports/PartA_Technical_Report.pdf](part_a/reports/PartA_Technical_Report.pdf). Its metrics label the default mock backend separately from the Qwen experiments, which must be run with Ollama before final submission.

## Part B

Individual prompt registries live under [`part_b/members/`](part_b/members/):

| Member | BITS ID | Path | Domain |
|--------|---------|------|--------|
| Venkata Srinivasa Rao Tunuguntla | 2025paml586 | `part_b/members/venkata_tunuguntla_2025paml586` | WES warehouse exceptions |
| Anil Kumar Reddy K | 2025paml538 | `part_b/members/anil_kumar_reddy_2025paml538` | DB ops incident triage |
| Nisha Palanisamy | 2025paml603 | `part_b/members/nisha_palanisamy_2025paml603` | OMS order exceptions |

```bash
cd part_b/members/<member_folder>
pip install -r requirements.txt
python token_count.py
python eval/evaluate.py --model mock --prompt-version latest
```

## Team

[TEAM.md](TEAM.md)

## Links

| Need | Link |
|------|------|
| GitHub | [bits-pgaiml-agai/pcam-zg516-a2](https://github.com/bits-pgaiml-agai/pcam-zg516-a2) |
| Related prior repo (Banking77) | [bits-pgaiml-agai/pcam-zg516-a1-banking77](https://github.com/bits-pgaiml-agai/pcam-zg516-a1-banking77) |
| Contact (2025paml538) | 2025paml538@wilp.bits-pilani.ac.in |
| Contact (2025paml603) | 2025paml603@wilp.bits-pilani.ac.in |
| Contact (2025paml586) | 2025paml586@wilp.bits-pilani.ac.in |
| Submission guide | [README.docx](README.docx) |
