from __future__ import annotations

import json
from pathlib import Path

from registry.registry import PromptRegistry


def approx_tokens(text: str) -> int:
    # Whitespace proxy plus char/4 blend to avoid under-count vs subword tokenizers.
    ws = len(text.split())
    ch = max(1, len(text) // 4)
    return max(ws, ch)


def main() -> None:
    root = Path(__file__).resolve().parent
    reg = PromptRegistry(root / "registry" / "prompts")
    rows = []
    total = 0
    # count latest version per id + all versions listed
    seen = set()
    for rec in reg.list():
        toks = approx_tokens(rec.template)
        rows.append({"id": rec.id, "version": rec.version, "tokens_approx": toks, "path": rec.path.name})
        key = (rec.id, rec.version)
        if key not in seen:
            total += toks
            seen.add(key)
    # assignment asks combined registry size; sum unique prompt versions
    payload = {
        "tokenizer": "approx_whitespace_and_char4_proxy",
        "per_prompt_version": rows,
        "total_tokens_all_versions": total,
        "latest_only_total": sum(
            max(r["tokens_approx"] for r in rows if r["id"] == pid)
            for pid in {r["id"] for r in rows}
        ),
        "min_tokens_any_version": min(r["tokens_approx"] for r in rows),
        "meets_4000_total": total >= 4000,
        "meets_500_each": all(r["tokens_approx"] >= 500 for r in rows),
    }
    out = root / "eval" / "results" / "token_counts.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
