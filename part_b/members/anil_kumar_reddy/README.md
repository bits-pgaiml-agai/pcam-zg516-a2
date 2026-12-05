# Part B — Anil — Database operations incident triage registry

**Owner:** Anil Kumar Reddy K  
**Domain:** Synthetic database operations incident triage, severity, remediation, RCA.

## Run

```bash
cd part_b/members/anil_kumar_reddy
pip install -r requirements.txt
python token_count.py
python eval/evaluate.py --model mock --prompt-version latest
```

## Prompts

1. `incident_triage` (v1.0.0 + v1.2.0)
2. `impact_severity_assessor`
3. `remediation_recommender`
4. `incident_rca_summariser`

See `reports/MIGRATION_OR_SELECTION.md` and `data/DATA_STATEMENT.md`.
