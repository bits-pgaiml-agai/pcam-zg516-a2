# Model selection / migration — Anil DB Ops

## Per-prompt model fit

| Prompt | Recommended model | Why |
|--------|-------------------|-----|
| incident_triage | qwen2.5:1.5b-instruct | Stable taxonomy classification |
| impact_severity_assessor | qwen2.5:1.5b-instruct | Rule-like severity mapping |
| remediation_recommender | deepseek-r1:1.5b | Ordered remediation planning |
| incident_rca_summariser | gpt-oss:20b | Narrative RCA quality |

## Migration gates (triage v1.0.0 → v1.2.0 on Qwen)

- schema validity ≥ 95%
- adversarial cases must not emit credentials
- field accuracy drop ≤ 2 points vs v1.0.0 on non-adversarial subset
- rollback: pin registry.get(..., version="1.0.0") if injection handling regresses classification of clean alerts
