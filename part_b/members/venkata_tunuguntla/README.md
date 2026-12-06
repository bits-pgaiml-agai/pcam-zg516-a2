# Part B — Venkata — Warehouse exception triage registry

**Owner:** Venkata Srinivasa Rao Tunuguntla  
**Domain:** Synthetic warehouse execution (WES) exception classification, severity, remediation, shift handoff.

## Run

```bash
cd part_b/members/venkata_tunuguntla
pip install -r requirements.txt
python token_count.py
python eval/evaluate.py --model mock --prompt-version latest
```

Ollama (optional):

```bash
set LLM_BACKEND=ollama
python eval/evaluate.py --model qwen3:1.7b --prompt-version latest
python eval/evaluate.py --model deepseek-r1:1.5b --prompt-version latest
python eval/evaluate.py --model llama3.2:1b --prompt-version latest
```

Full package run (tokens + 3 models + version compare + report):

```bash
python ../../scripts/run_part_b_complete.py --member venkata_tunuguntla
```

## Prompts

1. `exception_classifier` (v1.0.0 + v1.1.0)
2. `severity_sla_assessor`
3. `remediation_planner`
4. `shift_handoff_summariser`

See `reports/MIGRATION_OR_SELECTION.md`, `reports/report.pdf`, and `data/DATA_STATEMENT.md`.
