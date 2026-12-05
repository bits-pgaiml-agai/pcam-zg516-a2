# Model selection / migration — Venkata WES

## Per-prompt model fit (recommended)

| Prompt | Recommended model | Why |
|--------|-------------------|-----|
| exception_classifier | qwen2.5:1.5b-instruct | Fast structured classification, low latency |
| severity_sla_assessor | qwen2.5:1.5b-instruct | Deterministic rule-heavy JSON |
| remediation_planner | deepseek-r1:1.5b | Multi-step planning benefits from reasoning |
| shift_handoff_summariser | gpt-oss:20b | Longer summary quality when available |

## Migration plan (Qwen → DeepSeek for remediation)

- **Gate:** schema validity after repair ≥ 95%; mean field accuracy drop ≤ 2 points vs Qwen baseline on golden set.
- **Shadow:** run DeepSeek in shadow for 1 week on synthetic tickets; compare disagreement rate.
- **Rollback:** if P1 escalation field error rate rises or schema validity < 95%, pin remediation_planner back to Qwen variant.
- **Variant changes:** enable `strip_think_tags` for DeepSeek; keep temperature 0.
