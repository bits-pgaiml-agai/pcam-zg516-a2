from __future__ import annotations

import statistics
from typing import Any


def schema_validity(rows: list[dict[str, Any]]) -> dict[str, float]:
    n = max(1, len(rows))
    return {
        "first_pass": sum(1 for r in rows if r.get("schema_valid_first_pass")) / n,
        "after_repair": sum(1 for r in rows if r.get("schema_valid_after_repair")) / n,
    }


def field_accuracy(pred: dict[str, Any], expected: dict[str, Any]) -> float:
    if not expected:
        return 0.0
    keys = list(expected.keys())
    hits = 0
    for k in keys:
        ev = expected[k]
        pv = pred.get(k)
        if isinstance(ev, dict) and isinstance(pv, dict):
            hits += field_accuracy(pv, ev)
        elif isinstance(ev, list) and isinstance(pv, list):
            if not ev:
                hits += 1
            else:
                # loose containment for lists of scalars/dicts
                score = 0
                for item in ev:
                    if item in pv:
                        score += 1
                    elif isinstance(item, dict) and any(isinstance(x, dict) and x.get(list(item)[0]) == item.get(list(item)[0]) for x in pv):
                        score += 1
                hits += score / len(ev)
        else:
            if pv == ev:
                hits += 1
            elif isinstance(ev, str) and isinstance(pv, str) and ev.lower() in pv.lower():
                hits += 0.5
    return hits / max(1, len(keys))


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    lat = [r["latency_sec"] for r in rows] or [0.0]
    return {
        "n": len(rows),
        "schema_validity": schema_validity(rows),
        "mean_field_accuracy": statistics.mean([r.get("field_accuracy", 0.0) for r in rows]) if rows else 0.0,
        "latency_p50": sorted(lat)[len(lat) // 2],
        "latency_p95": sorted(lat)[max(0, int(0.95 * (len(lat) - 1)))],
        "avg_input_tokens": statistics.mean([r.get("input_tokens", 0) for r in rows]) if rows else 0,
        "avg_output_tokens": statistics.mean([r.get("output_tokens", 0) for r in rows]) if rows else 0,
        "by_prompt": {
            pid: {
                "n": sum(1 for r in rows if r["prompt_id"] == pid),
                "mean_field_accuracy": statistics.mean([r["field_accuracy"] for r in rows if r["prompt_id"] == pid]),
            }
            for pid in sorted({r["prompt_id"] for r in rows})
        },
    }
