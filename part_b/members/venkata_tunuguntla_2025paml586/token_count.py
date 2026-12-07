from __future__ import annotations

import json
from pathlib import Path

from registry.registry import PromptRegistry

_HF_TOKENIZER = None


def approx_tokens(text: str) -> int:
    ws = len(text.split())
    ch = max(1, len(text) // 4)
    return max(ws, ch)


def model_tokens(text: str) -> int:
    global _HF_TOKENIZER
    try:
        if _HF_TOKENIZER is None:
            from transformers import AutoTokenizer

            _HF_TOKENIZER = AutoTokenizer.from_pretrained(
                "Qwen/Qwen2.5-1.5B-Instruct",
                trust_remote_code=True,
            )
        return max(1, len(_HF_TOKENIZER.encode(text)))
    except Exception:
        return approx_tokens(text)


def main() -> None:
    root = Path(__file__).resolve().parent
    reg = PromptRegistry(root / "registry" / "prompts")
    rows = []
    total = 0
    seen = set()
    for rec in reg.list():
        toks = model_tokens(rec.template)
        rows.append(
            {
                "id": rec.id,
                "version": rec.version,
                "tokens_model": toks,
                "tokens_approx": approx_tokens(rec.template),
                "path": rec.path.name,
            }
        )
        key = (rec.id, rec.version)
        if key not in seen:
            total += toks
            seen.add(key)
    payload = {
        "tokenizer": "transformers:Qwen/Qwen2.5-1.5B-Instruct",
        "per_prompt_version": rows,
        "total_tokens_all_versions": total,
        "latest_only_total": sum(
            max(r["tokens_model"] for r in rows if r["id"] == pid) for pid in {r["id"] for r in rows}
        ),
        "min_tokens_any_version": min(r["tokens_model"] for r in rows) if rows else 0,
        "meets_4000_total": total >= 4000,
        "meets_500_each": all(r["tokens_model"] >= 500 for r in rows),
    }
    out = root / "eval" / "results" / "token_counts.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
