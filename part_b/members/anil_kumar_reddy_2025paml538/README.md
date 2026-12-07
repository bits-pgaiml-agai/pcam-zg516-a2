# Part B — Anil — Database operations incident triage registry

**Owner:** Anil Kumar Reddy K  
**BITS ID:** 2025paml538  
**Domain:** Synthetic database operations incident triage, severity, remediation, RCA.

## Run

```bash
cd part_b/members/anil_kumar_reddy_2025paml538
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
python ../../scripts/run_part_b_complete.py --member anil_kumar_reddy_2025paml538
```

## Prompts

1. `incident_triage` (v1.0.0 + v1.2.0)
2. `impact_severity_assessor`
3. `remediation_recommender`
4. `incident_rca_summariser`

See `reports/MIGRATION_OR_SELECTION.md`, `reports/report.pdf`, and `data/DATA_STATEMENT.md`.
