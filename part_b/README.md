# Part B — Versioned Prompt Registry (Group 15)

Part B is **individual**. Each member submits a self-contained package under `members/`:

```
part_b/
├── README.md
├── members/
│   ├── venkata_tunuguntla/   # Warehouse WES exception triage
│   ├── anil_kumar_reddy/     # Database operations incident triage
│   └── nisha_palanisamy/     # OMS / customer order exception triage
├── scripts/
└── _shared_templates/
```

| Member | Folder | Domain |
|--------|--------|--------|
| Venkata Srinivasa Rao Tunuguntla | [`members/venkata_tunuguntla/`](members/venkata_tunuguntla/) | Warehouse execution — exception triage & remediation |
| Anil Kumar Reddy K | [`members/anil_kumar_reddy/`](members/anil_kumar_reddy/) | Database operations — incident triage & recommendations |
| Nisha Palanisamy | [`members/nisha_palanisamy/`](members/nisha_palanisamy/) | OMS / customer order exception triage & customer updates |

Each package follows assignment §4.7 (`registry/`, `schemas/`, `data/`, `eval/`, `models/`, `token_count.py`).

```bash
cd part_b/members/<member_folder>
pip install -r requirements.txt
python token_count.py
python eval/evaluate.py --model mock --prompt-version latest
```

For open-weight runs (`qwen3:1.7b` / `deepseek-r1:1.5b` / `llama3.2:1b`), set `LLM_BACKEND=ollama` and pass `--model`.

```bash
# from part_b/
python scripts/run_part_b_complete.py --skip-pull
```

## Deliverables (per member)

| Artifact | Path |
|----------|------|
| Versioned prompts (≥4 prompts, ≥4k tokens total) | `registry/prompts/` + `eval/results/token_counts.json` |
| Golden set (≥20) | `data/golden/` |
| 3-model eval summaries | `eval/results/summary_*.json` |
| Prompt v1 vs v2 comparison | `eval/results/version_comparison.json` |
| Error analysis | `eval/results/error_analysis.json` |
| Model migration/selection note | `reports/MIGRATION_OR_SELECTION.md` |
| ≤8-page report | `reports/report.pdf` |

Completed locally with Ollama models `qwen3:1.7b`, `deepseek-r1:1.5b`, and `llama3.2:1b` (laptop-scale substitutes documented in each report).
