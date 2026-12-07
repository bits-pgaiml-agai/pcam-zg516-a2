from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
MEMBERS = {
    "venkata_tunuguntla_2025paml586": {
        "versioned_prompt": "exception_classifier",
        "v_old": "1.0.0",
        "v_new": "1.1.0",
        "bits_id": "2025paml586",
        "name": "Venkata Srinivasa Rao Tunuguntla",
    },
    "anil_kumar_reddy_2025paml538": {
        "versioned_prompt": "incident_triage",
        "v_old": "1.0.0",
        "v_new": "1.2.0",
        "bits_id": "2025paml538",
        "name": "Anil Kumar Reddy K",
    },
    "nisha_palanisamy_2025paml603": {
        "versioned_prompt": "order_exception_classifier",
        "v_old": "1.0.0",
        "v_new": "1.1.0",
        "bits_id": "2025paml603",
        "name": "Nisha Palanisamy",
    },
}
MODELS = [
    "qwen3:1.7b",
    "deepseek-r1:1.5b",
    "llama3.2:1b",
]
TOKEN_MODEL = "qwen3:1.7b"
OLLAMA = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
_HF_TOKENIZER = None


def run(cmd: list[str], cwd: Path) -> None:
    print(">>", " ".join(cmd), f"(cwd={cwd.name})")
    env = os.environ.copy()
    env["LLM_BACKEND"] = "ollama"
    env["PYTHONUNBUFFERED"] = "1"
    subprocess.run(cmd, cwd=str(cwd), check=True, env=env)


def ollama_ready(model: str) -> bool:
    try:
        data = httpx.get(f"{OLLAMA.rstrip('/')}/api/tags", timeout=30).json()
        names = {m.get("name") for m in data.get("models", [])}
        return model in names or any(name.startswith(model.split(":")[0]) and model in name for name in names)
    except Exception as exc:  # noqa: BLE001
        print("ollama tags failed:", exc)
        return False


def ensure_model(model: str) -> None:
    if ollama_ready(model):
        print(f"model ready: {model}")
        return
    print(f"pulling {model} ...")
    subprocess.run(["ollama", "pull", model], check=True)


def tokenize(text: str, model: str = TOKEN_MODEL) -> int:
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
        return max(1, max(len(text.split()), len(text) // 4))


def write_token_counts(member_dir: Path) -> dict[str, Any]:
    sys.path.insert(0, str(member_dir))
    from registry.registry import PromptRegistry  # noqa: WPS433

    reg = PromptRegistry(member_dir / "registry" / "prompts")
    rows = []
    total = 0
    seen = set()
    for rec in reg.list():
        toks = tokenize(rec.template)
        rows.append(
            {
                "id": rec.id,
                "version": rec.version,
                "tokens_model": toks,
                "tokens_approx": max(len(rec.template.split()), len(rec.template) // 4),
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
        "latest_only_total": sum(max(r["tokens_model"] for r in rows if r["id"] == pid) for pid in {r["id"] for r in rows}),
        "min_tokens_any_version": min(r["tokens_model"] for r in rows),
        "meets_4000_total": total >= 4000,
        "meets_500_each": all(r["tokens_model"] >= 500 for r in rows),
    }
    out = member_dir / "eval" / "results" / "token_counts.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if str(member_dir) in sys.path:
        sys.path.remove(str(member_dir))
    # clear imported package modules between members
    for mod in list(sys.modules):
        if mod.startswith(("registry", "schemas", "eval")):
            del sys.modules[mod]
    print(json.dumps({"member": member_dir.name, **{k: payload[k] for k in ("total_tokens_all_versions", "meets_4000_total", "meets_500_each")}}, indent=2))
    return payload


def slug(model: str) -> str:
    return model.replace(":", "_")


def load_summary(member_dir: Path, model: str) -> dict[str, Any]:
    path = member_dir / "eval" / "results" / f"summary_{slug(model)}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def load_cases(member_dir: Path, model: str) -> list[dict[str, Any]]:
    path = member_dir / "eval" / "results" / f"per_case_{slug(model)}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def version_compare(member_dir: Path, meta: dict[str, str], model: str) -> dict[str, Any]:
    prompt_id = meta["versioned_prompt"]
    for version in (meta["v_old"], meta["v_new"]):
        run(
            [
                sys.executable,
                "eval/evaluate.py",
                "--backend",
                "ollama",
                "--model",
                model,
                "--prompt-id",
                prompt_id,
                "--prompt-version",
                version,
            ],
            member_dir,
        )
        src = member_dir / "eval" / "results" / f"per_case_{slug(model)}.json"
        dst = member_dir / "eval" / "results" / f"per_case_{slug(model)}_{prompt_id}_v{version.replace('.', '_')}.json"
        summary_src = member_dir / "eval" / "results" / f"summary_{slug(model)}.json"
        summary_dst = member_dir / "eval" / "results" / f"summary_{slug(model)}_{prompt_id}_v{version.replace('.', '_')}.json"
        dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        summary_dst.write_text(summary_src.read_text(encoding="utf-8"), encoding="utf-8")

    old = json.loads(
        (
            member_dir
            / "eval"
            / "results"
            / f"summary_{slug(model)}_{prompt_id}_v{meta['v_old'].replace('.', '_')}.json"
        ).read_text(encoding="utf-8")
    )
    new = json.loads(
        (
            member_dir
            / "eval"
            / "results"
            / f"summary_{slug(model)}_{prompt_id}_v{meta['v_new'].replace('.', '_')}.json"
        ).read_text(encoding="utf-8")
    )
    delta_acc = new.get("mean_field_accuracy", 0.0) - old.get("mean_field_accuracy", 0.0)
    delta_schema = new.get("schema_validity", {}).get("after_repair", 0.0) - old.get("schema_validity", {}).get(
        "after_repair", 0.0
    )
    if delta_acc > 0.01:
        interpretation = "Newer prompt version improved mean field accuracy on the compared slice."
    elif delta_acc < -0.01:
        interpretation = "Newer prompt version traded some field accuracy; inspect failing cases before promoting."
    else:
        interpretation = "Field accuracy is effectively unchanged; prefer the newer version for clearer business rules."
    payload = {
        "prompt_id": prompt_id,
        "model": model,
        "old_version": meta["v_old"],
        "new_version": meta["v_new"],
        "old": old,
        "new": new,
        "delta_field_accuracy": delta_acc,
        "delta_schema_after_repair": delta_schema,
        "interpretation": interpretation,
    }
    (member_dir / "eval" / "results" / "version_comparison.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    return payload


def build_error_analysis(member_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for model in MODELS:
        for case in load_cases(member_dir, model):
            mode = None
            note = case.get("error") or ""
            if not case.get("schema_valid_after_repair"):
                mode = "schema_break"
            elif case.get("repaired") and not case.get("schema_valid_first_pass"):
                mode = "needed_repair"
            elif case.get("field_accuracy", 1.0) < 0.7:
                mode = "field_mismatch"
            if "<think>" in str(case.get("raw_preview", "")).lower():
                mode = mode or "think_tag_leak"
            if mode:
                rows.append(
                    {
                        "id": case.get("id"),
                        "model": model,
                        "failure_mode": mode,
                        "note": (note or f"field_accuracy={case.get('field_accuracy')}")[:240],
                        "prompt_id": case.get("prompt_id"),
                    }
                )
    rows = rows[:20]
    (member_dir / "eval" / "results" / "error_analysis.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return rows


def process_member(member: str, skip_pull: bool = False) -> None:
    meta = MEMBERS[member]
    member_dir = ROOT / "members" / member
    print(f"\n=== {member} ===")
    if not skip_pull:
        for model in MODELS:
            ensure_model(model)
    write_token_counts(member_dir)
    for model in MODELS:
        run(
            [
                sys.executable,
                "eval/evaluate.py",
                "--backend",
                "ollama",
                "--model",
                model,
                "--prompt-version",
                "latest",
            ],
            member_dir,
        )
    version_compare(member_dir, meta, "qwen3:1.7b")
    run(
        [
            sys.executable,
            "eval/evaluate.py",
            "--backend",
            "ollama",
            "--model",
            "qwen3:1.7b",
            "--prompt-version",
            "latest",
        ],
        member_dir,
    )
    build_error_analysis(member_dir)
    run([sys.executable, str(ROOT / "scripts" / "build_part_b_report.py"), "--member", member], ROOT)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--member", choices=sorted(MEMBERS) + ["all"], default="all")
    parser.add_argument("--skip-pull", action="store_true")
    args = parser.parse_args()
    started = time.time()
    members = sorted(MEMBERS) if args.member == "all" else [args.member]
    if not args.skip_pull:
        for model in MODELS:
            ensure_model(model)
    for member in members:
        process_member(member, skip_pull=True)
    print(f"Done in {time.time() - started:.1f}s")


if __name__ == "__main__":
    main()
