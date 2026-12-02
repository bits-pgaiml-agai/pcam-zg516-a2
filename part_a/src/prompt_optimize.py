from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import asdict, dataclass

from .config import EVIDENCE_DIR


@dataclass
class OptStep:
    iteration: int
    prompt_prefix: str
    score: float
    change: str


def _f1(prediction: str, reference: str) -> float:
    def tokens(text: str) -> list[str]:
        text = re.sub(r"([A-Za-z0-9_-]+\.pdf)\s+p\.\d+", " ", text, flags=re.IGNORECASE)
        return re.findall(r"[a-z0-9%+.-]+", text.lower())

    pred, gold = tokens(prediction), tokens(reference)
    if not pred or not gold:
        return float(pred == gold)
    common = sum((Counter(pred) & Counter(gold)).values())
    precision, recall = common / len(pred), common / len(gold)
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def optimize_prompt(
    base_policy: str,
    dev_queries: list[str],
    dev_answers: list[str],
    run_fn,
    max_iters: int = 3,
) -> list[OptStep]:
    """Evaluate successive policy edits on a development split and retain each score."""
    edits = [
        "For table questions, identify the requested row and column before answering.",
        "For diagram questions, use OCR text from the cited diagram page; do not infer unlabeled steps.",
        "Keep the answer brief and include the exact source filename and page containing the supporting fact.",
    ]
    prefix = base_policy.strip()
    history: list[OptStep] = []
    for iteration in range(max_iters):
        change = "baseline" if iteration == 0 else edits[min(iteration - 1, len(edits) - 1)]
        if iteration:
            prefix = f"{prefix} {change}"
        predictions = [run_fn(prefix, query) for query in dev_queries]
        scores = [_f1(prediction, answer) for prediction, answer in zip(predictions, dev_answers)]
        score = sum(scores) / len(scores) if scores else 0.0
        history.append(OptStep(iteration=iteration + 1, prompt_prefix=prefix, score=score, change=change))

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    out = EVIDENCE_DIR / "E8_self_improve_log.json"
    out.write_text(json.dumps([asdict(step) for step in history], indent=2), encoding="utf-8")
    return history
