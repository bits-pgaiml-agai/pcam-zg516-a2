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

For open-weight runs (Qwen / DeepSeek / gpt-oss), set `LLM_BACKEND=ollama` and pass `--model`.
