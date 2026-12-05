# Part B — Nisha — OMS order exception triage registry

**Owner:** Nisha Palanisamy  
**Domain:** Synthetic OMS / customer order exception classification, priority, resolution, customer updates.

## Run

`ash
cd part_b/members/nisha_palanisamy
pip install -r requirements.txt
python token_count.py
python eval/evaluate.py --model mock --prompt-version latest
`

## Prompts

1. order_exception_classifier (v1.0.0 + v1.1.0)
2. priority_impact_assessor
3. 
esolution_recommender
4. customer_update_summariser
