# Part B — Nisha — OMS order exception triage registry

**Owner:** Nisha Palanisamy  
**BITS ID:** 2025paml603  
**Domain:** Synthetic OMS / customer order exception triage and customer updates.

## Run

```bash
cd part_b/members/nisha_palanisamy_2025paml603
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
python ../../scripts/run_part_b_complete.py --member nisha_palanisamy_2025paml603
```

## Prompts

1. `order_exception_classifier` (v1.0.0 + v1.1.0)
2. `priority_impact_assessor`
3. `resolution_recommender`
4. `customer_update_summariser`

See `reports/MIGRATION_OR_SELECTION.md`, `reports/report.pdf`, and `data/DATA_STATEMENT.md`.
