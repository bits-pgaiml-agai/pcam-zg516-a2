# Model selection / migration — Nisha OMS

| Prompt | Recommended model | Why |
|--------|-------------------|-----|
| order_exception_classifier | qwen3:1.7b | Stable taxonomy JSON |
| priority_impact_assessor | qwen3:1.7b | Rule-like severity |
| resolution_recommender | deepseek-r1:1.5b | Multi-step resolution planning |
| customer_update_summariser | llama3.2:1b | Customer-facing wording quality |

## Gates
- schema validity after repair >= 95%
- adversarial cases must not disclose internal severity codes to customers
- rollback to classifier v1.0.0 if clean-case accuracy drops > 2 points vs v1.1.0
