from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import GOLDEN_DIR  # noqa: E402


def _row(
    qid: str,
    question: str,
    answer: str,
    source: str,
    modality: str,
    difficulty: str = "medium",
    page: int = 1,
) -> dict:
    return {
        "id": qid,
        "question": question,
        "answer": answer,
        "source": source,
        "page": page,
        "modality": modality,
        "difficulty": difficulty,
    }


def build_rows() -> list[dict]:
    """A balanced, source-labelled 36-case golden set (12 per modality)."""
    text_rows = [
        _row("T01", "What is the P95 put dwell SLA per induction cycle?", "P95 put dwell SLA is 90 seconds per induction cycle.", "WES-PUT-000.pdf", "text", "easy"),
        _row("T02", "What must be scanned before the next SKU is released to the wall?", "A put confirmation must be scanned before the next SKU is released to the wall.", "WES-PUT-000.pdf", "text", "easy"),
        _row("T03", "Which colors indicate the target cubby and a blocked lane?", "Light-directed put uses green for target cubby and red for blocked lane.", "WES-PUT-000.pdf", "text", "easy"),
        _row("T04", "At what congestion score is the shortest-path heuristic disabled?", "Shortest-path heuristic is disabled when congestion score exceeds 0.7.", "WES-PIC-001.pdf", "text", "easy"),
        _row("T05", "What scan sequence must pickers follow for each pick line?", "Pickers must scan location then SKU then quantity for each pick line.", "WES-PIC-001.pdf", "text", "easy"),
        _row("T06", "When is blind receiving blocked?", "Blind receiving is blocked when ASN lines exceed 200 without dock appointment.", "WES-ASN-002.pdf", "text", "easy"),
        _row("T07", "What exception code and time limit apply to damaged cartons?", "Damaged cartons must be booked to exception code RCV-DMG within 15 minutes.", "WES-ASN-002.pdf", "text", "medium"),
        _row("T08", "What is the maximum number of concurrent active waves per building?", "Maximum concurrent active waves per building is 8.", "WES-WAV-003.pdf", "text", "easy"),
        _row("T09", "What reservation success rate is required before wave release?", "Wave release is gated on inventory reservation success rate >= 98%.", "WES-WAV-003.pdf", "text", "medium"),
        _row("T10", "What inventory variance triggers a recount before adjustment posting?", "Variance above 2% triggers recount before adjustment posting.", "WES-INV-004.pdf", "text", "easy"),
        _row("T11", "How quickly must a put-wall recovery task open for a stuck-in-cubby incident?", "Stuck-in-cubby incidents open a put-wall recovery task within 5 minutes.", "WES-EXC-005.pdf", "text", "medium"),
        _row("T12", "What is the pack-station weight-check tolerance?", "Weight check tolerance is +/- 3% of expected ship weight.", "WES-PAC-006.pdf", "text", "easy"),
    ]

    table_rows = [
        _row("B01", "In WES-PUT-000, what is the SLA_sec for lane L1?", "Lane L1 has SLA_sec 90.", "WES-PUT-000.pdf", "table"),
        _row("B02", "In WES-PUT-000, how many cubbies does lane L2 have?", "Lane L2 has 10 cubbies.", "WES-PUT-000.pdf", "table"),
        _row("B03", "In WES-WAV-003, what priority is assigned to wave W-4?", "Wave W-4 has priority HIGH.", "WES-WAV-003.pdf", "table"),
        _row("B04", "In WES-WAV-003, what reservation percentage is listed for wave W-4?", "Wave W-4 reservation is 99.1 percent.", "WES-WAV-003.pdf", "table"),
        _row("B05", "In WES-INV-004, what ABC class is listed for SKU-0004?", "SKU-0004 has ABC class A.", "WES-INV-004.pdf", "table"),
        _row("B06", "In WES-INV-004, what is the on-hand quantity for SKU-0004?", "SKU-0004 on-hand quantity is 54.", "WES-INV-004.pdf", "table"),
        _row("B07", "In WES-PAC-006, what actual P95_latency_sec is shown?", "P95_latency_sec actual is 46 seconds.", "WES-PAC-006.pdf", "table"),
        _row("B08", "In WES-PAC-006, what actual Accuracy_% is shown?", "Accuracy_% actual is 99.1 percent.", "WES-PAC-006.pdf", "table"),
        _row("B09", "In WES-SHI-007, what is the target for P95_latency_sec?", "P95_latency_sec target is 90 seconds.", "WES-SHI-007.pdf", "table"),
        _row("B10", "In WES-SHI-007, how many Exceptions_per_hour are shown as actual?", "Exceptions_per_hour actual is 2.", "WES-SHI-007.pdf", "table"),
        _row("B11", "In WES-SYS-009, what actual Accuracy_% is shown?", "Accuracy_% actual is 99.4 percent.", "WES-SYS-009.pdf", "table"),
        _row("B12", "In WES-SYS-009, what actual Exceptions_per_hour is shown?", "Exceptions_per_hour actual is 4.", "WES-SYS-009.pdf", "table"),
    ]

    image_rows = []
    image_docs = [
        (0, "WES-PUT-000.pdf"), (4, "WES-INV-004.pdf"), (8, "WES-SAF-008.pdf"),
        (12, "WES-ASN-012.pdf"), (16, "WES-PAC-016.pdf"), (20, "WES-PUT-020.pdf"),
        (24, "WES-INV-024.pdf"), (28, "WES-SAF-028.pdf"), (32, "WES-ASN-032.pdf"),
        (36, "WES-PAC-036.pdf"), (40, "WES-PUT-040.pdf"), (44, "WES-INV-044.pdf"),
    ]
    for number, (doc_index, source) in enumerate(image_docs, start=1):
        step = (doc_index // 4) % 4 + 1
        image_rows.append(
            _row(
                f"I{number:02d}",
                f"In the {source} diagram, what step must complete before downstream release?",
                f"Diagram callout: step {step} must complete before downstream release.",
                source,
                "image",
                "medium",
                page=2,
            )
        )

    rows = text_rows + table_rows + image_rows
    assert len(rows) == 36
    assert {m: sum(r["modality"] == m for r in rows) for m in ("text", "table", "image")} == {
        "text": 12, "table": 12, "image": 12
    }
    return rows


def main() -> None:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    rows = build_rows()
    out = GOLDEN_DIR / "golden_set.jsonl"
    with out.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote {len(rows)} balanced golden questions → {out}")


if __name__ == "__main__":
    main()
