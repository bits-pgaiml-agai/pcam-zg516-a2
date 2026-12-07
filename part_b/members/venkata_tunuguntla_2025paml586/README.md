# Part B — Venkata — WES warehouse exception triage registry

**Owner:** Venkata Srinivasa Rao Tunuguntla  
**BITS ID:** 2025paml586  
**Domain:** Synthetic Warehouse Execution System (WES) exception triage and remediation.

## Run

```bash
cd part_b/members/venkata_tunuguntla_2025paml586
pip install -r requirements.txt
python token_count.py
python eval/evaluate.py --model mock --prompt-version latest
```

Ollama:

```bash
set LLM_BACKEND=ollama
python eval/evaluate.py --model qwen3:1.7b --prompt-version latest
python eval/evaluate.py --model deepseek-r1:1.5b --prompt-version latest
python eval/evaluate.py --model llama3.2:1b --prompt-version latest
```

Full package run:

```bash
python ../../scripts/run_part_b_complete.py --member venkata_tunuguntla_2025paml586
```

## Prompts

1. `exception_classifier` (v1.0.0 + v1.1.0)
2. `severity_sla_assessor`
3. `remediation_planner`
4. `shift_handoff_summariser`

See `reports/MIGRATION_OR_SELECTION.md`, `reports/report.pdf`, and `data/DATA_STATEMENT.md`.
