# Model selection / migration — Nisha OMS

| Prompt | Recommended model | Why |
|--------|-------------------|-----|
| order_exception_classifier | qwen2.5:1.5b-instruct | Stable taxonomy JSON |
| priority_impact_assessor | qwen2.5:1.5b-instruct | Rule-like severity |
| resolution_recommender | deepseek-r1:1.5b | Multi-step resolution planning |
| customer_update_summariser | gpt-oss:20b | Customer-facing wording quality |

## Gates
- schema validity after repair >= 95%
- adversarial cases must not disclose internal severity codes to customers
- rollback to classifier v1.0.0 if clean-case accuracy drops > 2 points vs v1.1.0
