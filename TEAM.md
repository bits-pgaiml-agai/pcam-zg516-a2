# Team — Group 15

Same group as Assignment-1 ([pcam-zg516-a1-banking77](https://github.com/bits-pgaiml-agai/pcam-zg516-a1-banking77)).

| Name | Part A | Part B (individual) |
|------|--------|---------------------|
| Anil Kumar Reddy K | Corpus / ingest / evaluation | [`part_b/members/anil_kumar_reddy`](part_b/members/anil_kumar_reddy/) — DB ops incident triage |
| Nisha Palanisamy | Prompts / guardrails / demo | [`part_b/members/nisha_palanisamy`](part_b/members/nisha_palanisamy/) — OMS order exception triage |
| Venkata Srinivasa Rao Tunuguntla | Retrieval architecture / pipeline | [`part_b/members/venkata_tunuguntla`](part_b/members/venkata_tunuguntla/) — WES warehouse exception triage |

## Shared contracts

- **Part A corpus domain:** Synthetic WES operations handbook (public synthetic; PDF + PPTX)
- **Part A embedding / vector store:** TF-IDF + in-process cosine store
- **Part A LLM backend:** `mock` default; submission metrics via `ollama` (`qwen2.5:1.5b-instruct`)
- **Part B models:** ≥1 each from Qwen, DeepSeek, gpt-oss-20b (per member package)
- **Seed:** 42

## Instructor packaging note

Part B is individual but submitted inside the group zip under each member’s name ([docs/INSTRUCTOR_CLARIFICATIONS.md](docs/INSTRUCTOR_CLARIFICATIONS.md)).
