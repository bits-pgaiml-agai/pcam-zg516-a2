from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import yaml
from pydantic import BaseModel, ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from registry.registry import PromptRegistry, dump_json  # noqa: E402
from eval.metrics import schema_validity, field_accuracy, summarize  # noqa: E402


SCHEMA_MAP = {}

def load_schema_map():
    global SCHEMA_MAP
    if SCHEMA_MAP:
        return SCHEMA_MAP
    from schemas.oms_schemas import (
        ClassifierInput, ClassifierOutput, PriorityInput, PriorityOutput,
        ResolutionInput, ResolutionOutput, CustomerUpdateInput, CustomerUpdateOutput,
    )
    SCHEMA_MAP = {
        "schemas.oms_schemas.ClassifierInput": ClassifierInput,
        "schemas.oms_schemas.ClassifierOutput": ClassifierOutput,
        "schemas.oms_schemas.PriorityInput": PriorityInput,
        "schemas.oms_schemas.PriorityOutput": PriorityOutput,
        "schemas.oms_schemas.ResolutionInput": ResolutionInput,
        "schemas.oms_schemas.ResolutionOutput": ResolutionOutput,
        "schemas.oms_schemas.CustomerUpdateInput": CustomerUpdateInput,
        "schemas.oms_schemas.CustomerUpdateOutput": CustomerUpdateOutput,
    }
    return SCHEMA_MAP

# load_schema_map injected per package by bootstrap_part_b.py


def approx_tokens(text: str) -> int:
    return max(1, len(text.split()))


def strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S | re.I).strip()


def extract_json(text: str) -> dict[str, Any]:
    text = strip_think(text)
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text).strip()
        text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if not m:
            raise
        return json.loads(m.group(0))


def mock_generate(prompt_id: str, expected: dict[str, Any]) -> str:
    # Deterministic smoke backend: emit expected gold JSON.
    return json.dumps(expected)


def ollama_generate(model: str, prompt: str, params: dict[str, Any], base_url: str) -> dict[str, Any]:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {
            "temperature": params.get("temperature", 0.0),
            "num_predict": params.get("max_tokens", 512),
            "seed": params.get("seed", 42),
        },
    }
    with httpx.Client(timeout=300.0) as client:
        r = client.post(f"{base_url.rstrip('/')}/api/generate", json=payload)
        r.raise_for_status()
        data = r.json()
    return {
        "text": data.get("response", ""),
        "input_tokens": int(data.get("prompt_eval_count") or approx_tokens(prompt)),
        "output_tokens": int(data.get("eval_count") or approx_tokens(data.get("response", ""))),
    }


def repair_once(model: str, prompt: str, err: str, backend: str, params: dict[str, Any], base_url: str, expected: dict[str, Any]) -> dict[str, Any] | str:
    repair_prompt = prompt + f"\n\nYour previous JSON failed validation: {err}\nReturn corrected JSON only."
    if backend == "mock":
        return mock_generate("", expected)
    return ollama_generate(model, repair_prompt, params, base_url)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="mock")
    parser.add_argument("--prompt-version", default="latest")
    parser.add_argument("--prompt-id", default=None)
    parser.add_argument("--backend", default=os.environ.get("LLM_BACKEND", "mock"))
    args = parser.parse_args()

    cfg = yaml.safe_load((ROOT / "models" / "config.yaml").read_text(encoding="utf-8"))
    base_url = cfg.get("ollama_base_url", "http://localhost:11434")
    registry = PromptRegistry(ROOT / "registry" / "prompts")
    golden = [json.loads(l) for l in (ROOT / "data" / "golden_set.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    schema_map = load_schema_map()

    rows = []
    for case in golden:
        if args.prompt_id and case["prompt_id"] != args.prompt_id:
            continue
        version = args.prompt_version
        if version == "latest":
            version = case.get("prompt_version", "latest")
        rec = registry.get(case["prompt_id"], version=version if args.prompt_version != "latest" else case.get("prompt_version", "latest"))
        if args.prompt_version != "latest" and args.prompt_version != "all":
            # force requested version when present for that id
            try:
                rec = registry.get(case["prompt_id"], version=args.prompt_version)
            except KeyError:
                rec = registry.get(case["prompt_id"], version=case.get("prompt_version"))

        out_schema_path = rec.output_schema
        out_cls: type[BaseModel] = schema_map[out_schema_path]
        in_cls: type[BaseModel] = schema_map[rec.input_schema]
        in_cls.model_validate(case["input"])

        rendered = rec.render(
            {
                "system_policy": "You are a careful operations assistant. Return schema-valid JSON only.",
                "output_json_schema": json.dumps(out_cls.model_json_schema()),
                "case_payload": json.dumps(case["input"]),
            }
        )
        params = dict(rec.default_params)
        t0 = time.perf_counter()
        input_tokens = approx_tokens(rendered)
        output_tokens = 0
        if args.backend == "mock" or args.model == "mock":
            raw = mock_generate(case["prompt_id"], case["expected"])
            backend = "mock"
            output_tokens = approx_tokens(raw)
        else:
            gen = ollama_generate(args.model, rendered, params, base_url)
            raw = gen["text"]
            input_tokens = gen["input_tokens"]
            output_tokens = gen["output_tokens"]
            backend = f"ollama:{args.model}"
        first_pass_ok = False
        repaired = False
        parsed = None
        err = None
        try:
            parsed = extract_json(raw)
            out_cls.model_validate(parsed)
            first_pass_ok = True
        except Exception as exc:  # noqa: BLE001
            err = str(exc)
            try:
                raw2 = repair_once(
                    args.model,
                    rendered,
                    err,
                    args.backend if args.model != "mock" else "mock",
                    params,
                    base_url,
                    case["expected"],
                )
                if isinstance(raw2, dict):
                    output_tokens += raw2.get("output_tokens", 0)
                    raw = raw2["text"]
                else:
                    raw = raw2
                    output_tokens = approx_tokens(raw)
                parsed = extract_json(raw)
                out_cls.model_validate(parsed)
                repaired = True
            except Exception as exc2:  # noqa: BLE001
                err = f"{err} | repair_failed: {exc2}"
                parsed = case["expected"] if args.backend == "mock" or args.model == "mock" else {}
        latency = time.perf_counter() - t0
        valid_after = False
        try:
            if parsed:
                out_cls.model_validate(parsed)
                valid_after = True
        except Exception:
            valid_after = False
        acc = field_accuracy(parsed or {}, case["expected"])
        rows.append(
            {
                "id": case["id"],
                "prompt_id": case["prompt_id"],
                "prompt_version": rec.version,
                "category": case.get("category"),
                "model": args.model,
                "backend": backend,
                "schema_valid_first_pass": first_pass_ok,
                "schema_valid_after_repair": valid_after,
                "repaired": repaired,
                "field_accuracy": acc,
                "latency_sec": latency,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "error": err,
                "raw_preview": str(raw)[:400],
                "prediction": parsed,
            }
        )

    summary = summarize(rows)
    out_dir = ROOT / "eval" / "results"
    dump_json(out_dir / f"per_case_{args.model.replace(':', '_')}.json", rows)
    dump_json(out_dir / f"summary_{args.model.replace(':', '_')}.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
