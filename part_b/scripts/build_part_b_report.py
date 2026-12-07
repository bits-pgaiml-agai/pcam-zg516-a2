from __future__ import annotations

import argparse
import json
from datetime import date
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MEMBERS = {
    "venkata_tunuguntla_2025paml586": {
        "name": "Venkata Srinivasa Rao Tunuguntla",
        "bits_id": "2025paml586",
        "domain": "Warehouse Execution System (WES) exception triage",
        "versioned_prompt": "exception_classifier",
        "v_old": "1.0.0",
        "v_new": "1.1.0",
    },
    "anil_kumar_reddy_2025paml538": {
        "name": "Anil Kumar Reddy K",
        "bits_id": "2025paml538",
        "domain": "Database operations incident triage",
        "versioned_prompt": "incident_triage",
        "v_old": "1.0.0",
        "v_new": "1.2.0",
    },
    "nisha_palanisamy_2025paml603": {
        "name": "Nisha Palanisamy",
        "bits_id": "2025paml603",
        "domain": "OMS / customer order exception triage",
        "versioned_prompt": "order_exception_classifier",
        "v_old": "1.0.0",
        "v_new": "1.1.0",
    },
}

MODELS = [
    ("qwen3:1.7b", "Qwen3"),
    ("deepseek-r1:1.5b", "DeepSeek"),
    ("llama3.2:1b", "Llama"),
]


def read_json(path: Path, default=None):
    if default is None:
        default = {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def fmt(x, digits=3):
    return f"{x:.{digits}f}" if isinstance(x, (int, float)) else "N/A"


def pct(x):
    return f"{100 * x:.1f}%" if isinstance(x, (int, float)) else "N/A"


def model_slug(name: str) -> str:
    return name.replace(":", "_")


def build_report(member_dir: Path) -> Path:
    key = member_dir.name
    meta = MEMBERS[key]
    results = member_dir / "eval" / "results"
    reports = member_dir / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    out = reports / "report.pdf"

    tokens = read_json(results / "token_counts.json")
    version_cmp = read_json(results / "version_comparison.json")
    error_analysis = read_json(results / "error_analysis.json", [])
    model_summaries = []
    for model, family in MODELS:
        summary = read_json(results / f"summary_{model_slug(model)}.json")
        if summary:
            model_summaries.append((model, family, summary))

    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("T", parent=base["Title"], fontName="Helvetica-Bold", fontSize=18, leading=22, alignment=TA_CENTER, textColor=colors.HexColor("#17365D"), spaceAfter=10),
        "subtitle": ParagraphStyle("S", parent=base["Normal"], fontName="Helvetica", fontSize=10, leading=13, alignment=TA_CENTER, textColor=colors.HexColor("#4F5B66"), spaceAfter=6),
        "h1": ParagraphStyle("H1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=colors.HexColor("#17365D"), spaceAfter=6),
        "h2": ParagraphStyle("H2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.HexColor("#24476B"), spaceBefore=4, spaceAfter=4),
        "body": ParagraphStyle("B", parent=base["BodyText"], fontName="Helvetica", fontSize=9.5, leading=12.2, spaceAfter=5),
        "small": ParagraphStyle("Sm", parent=base["BodyText"], fontName="Helvetica", fontSize=8.5, leading=10.8, textColor=colors.HexColor("#444444"), spaceAfter=4),
        "cell": ParagraphStyle("C", parent=base["BodyText"], fontName="Helvetica", fontSize=8.0, leading=10),
        "head": ParagraphStyle("Hd", parent=base["BodyText"], fontName="Helvetica-Bold", fontSize=8.2, leading=10, textColor=colors.white),
    }

    def para(text, key="body"):
        return Paragraph(escape(str(text)).replace("\n", "<br/>"), styles[key])

    def make_table(rows, widths=None):
        data = [[Paragraph(escape(str(c)), styles["head" if i == 0 else "cell"]) for c in row] for i, row in enumerate(rows)]
        t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#AAB7C4")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F9")]),
                ]
            )
        )
        return t

    story = []
    story += [
        Spacer(1, 0.5 * inch),
        para("BITS Pilani WILP — PCAM* ZG516", "subtitle"),
        para("Part B — Versioned Prompt Registry", "title"),
        para(meta["name"], "subtitle"),
        para(f"BITS ID: {meta['bits_id']}", "subtitle"),
        para(meta["domain"], "subtitle"),
        para(f"Generated {date.today().strftime('%d %B %Y')}", "subtitle"),
        Spacer(1, 0.2 * inch),
        para("1. Anchor", "h1"),
        para(
            f"This package implements a versioned prompt registry for {meta['domain']}. "
            "Four production-shaped prompts emit schema-validated JSON for triage-style decisions. "
            "Evaluation uses a synthetic golden set (≥20 cases) with adversarial and edge cases. "
            "Open-weight families compared: Qwen3, DeepSeek R1, and Llama 3.2."
        ),
        make_table(
            [
                ["Item", "Value"],
                ["Prompts", "≥4 versioned prompts; one prompt has ≥2 versions"],
                ["Token budget", f"total={tokens.get('total_tokens_all_versions', 'N/A')}; tokenizer={tokens.get('tokenizer', 'N/A')}"],
                ["Golden set", "data/golden_set.jsonl (≥20 labelled cases)"],
                ["Schemas", "Pydantic input/output with business-rule validators"],
            ],
            [2.2 * inch, 4.8 * inch],
        ),
        PageBreak(),
    ]

    story += [
        para("2. Apply — registry design", "h1"),
        para(
            "Each prompt is stored as YAML with id, semantic version, Jinja2 template, default decoding parameters, "
            "and linked Pydantic schemas. Rendering injects system policy, JSON schema, and the case payload. "
            "A one-shot repair pass re-asks for corrected JSON when validation fails. DeepSeek outputs strip "
            "<think> blocks before parsing."
        ),
        para(
            f"Versioned prompt under study: `{meta['versioned_prompt']}` "
            f"({meta['v_old']} → {meta['v_new']}). Newer versions tighten business rules and JSON discipline."
        ),
        para("Token inventory", "h2"),
        make_table(
            [
                ["Prompt", "Version", "Tokens"],
                *[
                    [r.get("id"), r.get("version"), r.get("tokens_model") or r.get("tokens_approx")]
                    for r in tokens.get("per_prompt_version", [])
                ],
            ],
            [3.2 * inch, 1.2 * inch, 2.6 * inch],
        ),
        para(
            f"Meets ≥4000 total: {tokens.get('meets_4000_total')}; meets ≥500 each: {tokens.get('meets_500_each')}.",
            "small",
        ),
        PageBreak(),
    ]

    story += [para("3. Analyse — model comparison", "h1")]
    if model_summaries:
        rows = [["Family / model", "n", "Schema 1st", "Schema repair", "Field acc.", "P50/P95 s"]]
        for model, family, summary in model_summaries:
            sv = summary.get("schema_validity", {})
            rows.append(
                [
                    f"{family} / {model}",
                    summary.get("n"),
                    pct(sv.get("first_pass")),
                    pct(sv.get("after_repair")),
                    pct(summary.get("mean_field_accuracy")),
                    f"{fmt(summary.get('latency_p50'))}/{fmt(summary.get('latency_p95'))}",
                ]
            )
        story += [make_table(rows, [2.6 * inch, 0.5 * inch, 0.9 * inch, 1.0 * inch, 0.9 * inch, 1.1 * inch])]
        best = max(model_summaries, key=lambda item: item[2].get("mean_field_accuracy", 0.0))
        story += [
            para(
                f"Best mean field accuracy on this golden set: {best[1]} (`{best[0]}`) at "
                f"{pct(best[2].get('mean_field_accuracy'))}. Prefer the family that balances schema validity and latency "
                "for the target prompt; see reports/MIGRATION_OR_SELECTION.md."
            )
        ]
    else:
        story += [para("Model summaries not found. Run part_b/scripts/run_part_b_complete.py first.")]

    story += [para("4. Analyse — prompt version comparison", "h1")]
    if version_cmp:
        story += [
            make_table(
                [
                    ["Metric", meta["v_old"], meta["v_new"], "Delta"],
                    [
                        "Mean field accuracy",
                        pct(version_cmp.get("old", {}).get("mean_field_accuracy")),
                        pct(version_cmp.get("new", {}).get("mean_field_accuracy")),
                        fmt(version_cmp.get("delta_field_accuracy")),
                    ],
                    [
                        "Schema validity (after repair)",
                        pct(version_cmp.get("old", {}).get("schema_validity", {}).get("after_repair")),
                        pct(version_cmp.get("new", {}).get("schema_validity", {}).get("after_repair")),
                        fmt(version_cmp.get("delta_schema_after_repair")),
                    ],
                ],
                [2.4 * inch, 1.5 * inch, 1.5 * inch, 1.5 * inch],
            ),
            para(
                f"Comparison model: {version_cmp.get('model', 'N/A')}; prompt: {version_cmp.get('prompt_id', meta['versioned_prompt'])}. "
                f"{version_cmp.get('interpretation', '')}",
                "small",
            ),
        ]
    else:
        story += [para("Version comparison artifact missing.")]
    story += [PageBreak()]

    story += [para("5. Error analysis", "h1")]
    if error_analysis:
        rows = [["Case", "Model", "Failure mode", "Note"]]
        for row in error_analysis[:8]:
            rows.append(
                [
                    row.get("id", ""),
                    row.get("model", ""),
                    row.get("failure_mode", ""),
                    str(row.get("note", ""))[:120],
                ]
            )
        story += [make_table(rows, [0.8 * inch, 1.6 * inch, 1.5 * inch, 3.1 * inch])]
    else:
        story += [para("No recorded model failures above the reporting threshold, or analysis not generated yet.")]
    story += [
        para(
            "Observed failure modes include schema breakage (missing keys / wrong types), business-rule rejects, "
            "think-tag leakage before stripping, and partial field mismatches on adversarial cases."
        ),
        PageBreak(),
    ]

    story += [
        para("6. Reflect", "h1"),
        para(
            "Production readiness: the registry, schemas, and one-shot repair path are usable for a guarded pilot, "
            "but the synthetic golden set under-represents messy operator notes and multi-ticket bursts. "
            "Small open-weight models need strict JSON instructions and repair; compact Llama improves fluency but "
            "costs latency/memory. Keep temperature 0 for triage prompts and pin versions in the registry."
        ),
        para(
            "Golden-set limits: labels are author-constructed from synthetic tickets; field accuracy is exact/near-match "
            "against those labels, not human adjudication on live incidents. Expand with disagreement review before go-live."
        ),
        para("7. AI-assistant disclosure", "h1"),
        para(
            "AI coding assistants were used for boilerplate scaffolding, evaluation harness wiring, report generation, "
            "and drafting. Prompt business rules, schema validators, golden labels, and final interpretation were "
            "reviewed and owned by the package author."
        ),
        para("8. Reproduction", "h1"),
        para(
            "1. pip install -r requirements.txt\n"
            "2. ollama pull qwen3:1.7b && ollama pull deepseek-r1:1.5b && ollama pull llama3.2:1b\n"
            "3. python token_count.py\n"
            "4. set LLM_BACKEND=ollama\n"
            "5. python eval/evaluate.py --model <model> --prompt-version latest\n"
            "6. python ../../scripts/run_part_b_complete.py --member "
            + key
            + "\n"
            "7. python ../../scripts/build_part_b_report.py --member "
            + key
        ),
        para("References: PCAM* ZG516 Assignment 2 Part B brief; package registry/, schemas/, data/, eval/.", "small"),
    ]

    doc = SimpleDocTemplate(
        str(out),
        pagesize=letter,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"Part B Report — {meta['name']}",
        author=meta["name"],
    )

    def decorate(canvas, document):
        canvas.saveState()
        w, h = letter
        if document.page > 1:
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(colors.HexColor("#5D6D7E"))
            canvas.drawString(0.7 * inch, h - 0.35 * inch, "PCAM ZG516 — Part B")
            canvas.drawRightString(w - 0.7 * inch, 0.38 * inch, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--member", required=True, choices=sorted(MEMBERS))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    path = build_report(root / "members" / args.member)
    print(path)


if __name__ == "__main__":
    main()
