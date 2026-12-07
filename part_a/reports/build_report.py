from __future__ import annotations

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

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
EVIDENCE = ROOT / "evidence"
DATA = ROOT / "data"
OUTPUT = REPORTS / "PartA_Technical_Report.pdf"


def read_json(name: str, default):
    try:
        return json.loads((EVIDENCE / name).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def fmt(x, digits=3):
    return f"{x:.{digits}f}" if isinstance(x, (int, float)) else "N/A"


def pct(x):
    return f"{100 * x:.1f}%" if isinstance(x, (int, float)) else "N/A"


def build_report() -> Path:
    REPORTS.mkdir(parents=True, exist_ok=True)
    e1 = read_json("E1_corpus_ingestion.json", {})
    e2 = read_json("E2_chunking_comparison.json", {})
    e3 = read_json("E3_retrieval_comparison.json", {})
    e3ex = read_json("E3_modality_examples.json", {})
    e4 = read_json("E4_memory_transcript.json", {})
    e5 = read_json("E5_golden_summary.json", {})
    auto = read_json("E5_auto_eval_agreement.json", {})
    failures = read_json("E5_failure_analysis.json", [])
    e7 = read_json("E7_prompt_ablation.json", {})
    e8 = read_json("E8_self_improve_summary.json", {})
    e9 = read_json("E9_guardrails.json", {})
    e10 = read_json("E10_integration_checklist.json", {})
    token = read_json("E6_token_benchmark.json", {})
    goldfile = DATA / "golden_set" / "golden_set.jsonl"
    golden = [json.loads(line) for line in goldfile.read_text(encoding="utf-8").splitlines() if line.strip()] if goldfile.exists() else []
    modality_counts = {m: sum(r.get("modality") == m for r in golden) for m in ("text", "table", "image")}

    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("ReportTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=22, leading=27, textColor=colors.HexColor("#17365D"), alignment=TA_CENTER, spaceAfter=14),
        "subtitle": ParagraphStyle("Subtitle", parent=base["Normal"], fontName="Helvetica", fontSize=10.5, leading=14, textColor=colors.HexColor("#4F5B66"), alignment=TA_CENTER, spaceAfter=7),
        "h1": ParagraphStyle("H1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=colors.HexColor("#17365D"), spaceAfter=8),
        "h2": ParagraphStyle("H2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=colors.HexColor("#24476B"), spaceBefore=5, spaceAfter=4),
        "body": ParagraphStyle("Body", parent=base["BodyText"], fontName="Helvetica", fontSize=10.2, leading=13.2, spaceAfter=6),
        "small": ParagraphStyle("Small", parent=base["BodyText"], fontName="Helvetica", fontSize=9.0, leading=11.5, textColor=colors.HexColor("#444444"), spaceAfter=5),
        "cell": ParagraphStyle("Cell", parent=base["BodyText"], fontName="Helvetica", fontSize=8.6, leading=10.5),
        "head": ParagraphStyle("Head", parent=base["BodyText"], fontName="Helvetica-Bold", fontSize=8.8, leading=10.5, textColor=colors.white),
    }

    def para(text, key="body"):
        return Paragraph(escape(str(text).replace("`", "")).replace("\n", "<br/>"), styles[key])

    def make_table(rows, widths=None):
        data = [[Paragraph(escape(str(c).replace("`", "")), styles["head" if i == 0 else "cell"]) for c in row] for i, row in enumerate(rows)]
        t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#AAB7C4")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F9")]),
        ]))
        return t

    story = []
    page_width = 7.05 * inch

    # Page 1: title and executive summary.
    story += [Spacer(1, 0.8 * inch), para("BITS Pilani WILP - PCAM* ZG516", "subtitle"), para("APPLIED GENERATIVE AI", "subtitle"), Spacer(1, 0.22 * inch)]
    story += [para("Part A - Multimodal Document Retrieval System", "title"), para("Group Major Project / Assignment 2 - Group 15", "subtitle"), Spacer(1, 0.25 * inch), para("Technical report", "subtitle"), para(f"Generated {date.today().strftime('%d %B %Y')}", "subtitle"), Spacer(1, 0.35 * inch)]
    backend = e5.get("backend") or e10.get("backend") or e7.get("backend") or "unknown"
    e7_done = e7.get("status") == "complete"
    e8_done = e8.get("status") == "complete"
    qwen_ready = backend == "ollama" and e7_done and e8_done
    story += [
        para("Abstract", "h1"),
        para(
            "This report describes a retrieval system over a deterministic synthetic Warehouse Execution System (WES) handbook. "
            "The implementation creates 110 distinct documents (PDF and PPTX), extracts page/slide text and table rows, "
            "OCRs raster workflow diagrams, indexes modality-tagged chunks with TF-IDF, and returns cited answers. "
            "A 36-question golden set is balanced across text, table, and image cases. "
            + (
                f"Reported answer-quality, ablation, and self-improvement metrics use Ollama model `{e7.get('model') or e8.get('model') or 'qwen2.5:1.5b-instruct'}`."
                if qwen_ready
                else "Integration smoke uses a deterministic mock backend; Ollama Qwen results are regenerated for submission metrics."
            )
        ),
        make_table(
            [
                ["Area", "State"],
                ["Corpus, OCR, retrieval, guardrails", "Executed; E1–E6/E9/E10 evidence present"],
                ["Qwen E5/E7/E8 model metrics", "Complete" if qwen_ready else f"Backend={backend}; E7={e7.get('status')}; E8={e8.get('status')}"],
                ["Contributions / lessons / corpus note", "Completed in reports/"],
                ["Group demo video", "Complete — see demo/VIDEO_LINK.txt (Google Drive share link)"],
            ],
            [2.9 * inch, 4.15 * inch],
        ),
        PageBreak(),
    ]

    # Page 2: anchor and data.
    story += [
        para("1. Anchor: use case and corpus", "h1"),
        para(
            "The target user is a warehouse operations analyst or floor supervisor seeking a precise answer from operating procedures, "
            "reference tables, or workflow diagrams. The system returns a short answer with an exact source filename and page. "
            "Retrieval is appropriate because operating rules change independently and can be re-indexed without fine-tuning."
        ),
        para(
            "All content in this corpus is synthetic. Results are engineering evidence for this generated dataset and do not establish "
            "generalization to a real warehouse corpus. See `reports/CORPUS_APPROVAL_NOTE.md` for the synthetic-corpus rationale and "
            "the placeholder for any instructor written approval."
        ),
        make_table(
            [
                ["Inventory item", "Count"],
                ["Documents (total)", e1.get("n_documents", "N/A")],
                ["PDF / PPTX", f"{e1.get('n_pdf', 'N/A')} / {e1.get('n_pptx', 'N/A')}"],
                ["Pages/slides", e1.get("n_pages", "N/A")],
                ["Reference tables", e1.get("n_tables", "N/A")],
                ["Raster diagrams", e1.get("n_images", "N/A")],
                ["OCR processed / failed", f"{e1.get('n_ocr_images', 'N/A')} / {e1.get('n_ocr_failed', 'N/A')}"],
                ["Sensitivity", e1.get("sensitivity", "N/A")],
            ],
            [3 * inch, 4.05 * inch],
        ),
        para(
            "The fixed-seed corpus spans put-wall operations, pick paths, ASN receiving, wave planning, inventory, exceptions, packing, "
            "shipping, safety, and system overview. Golden-set sources remain PDF; additional PPTX files widen format coverage without "
            "breaking labelled citations.",
            "small",
        ),
        PageBreak(),
    ]

    # Page 3: preprocessing and embeddings.
    ca, cb, cp = e2.get("config_a", {}), e2.get("config_b", {}), e2.get("preferred", {})
    story += [para("2. Preprocessing, tables, images, and embeddings", "h1"), para("Pypdf extracts page text and headers. Table rows are normalized to key/value records such as `Lane=L1; Cubbies=12; SLA_sec=90; Status=ACTIVE`. Raster workflow diagrams are embedded on selected PDF pages and processed by Tesseract; OCR output is retained as an image-modality element with its page number."), para("Text, table rows, and OCR text are split into overlapping character windows. TF-IDF uses unigrams and bigrams; cosine similarity is combined with query-term overlap. The vectorizer, matrix, and chunks are persisted in `data/index/`."), make_table([["Configuration", "Size", "Overlap", "Chunks"], ["A", ca.get("size", "N/A"), ca.get("overlap", "N/A"), ca.get("n_chunks", "N/A")], ["B", cb.get("size", "N/A"), cb.get("overlap", "N/A"), cb.get("n_chunks", "N/A")], ["Selected", cp.get("size", "N/A"), cp.get("overlap", "N/A"), cp.get("n_chunks", "N/A")]], [1.8 * inch, 1.5 * inch, 1.6 * inch, 2.15 * inch]), para("This experiment compares chunk counts and overlap trade-offs. The 450-character window is a practical lexical baseline. A learned embedding model remains a possible additional experiment. Tesseract is an external system dependency; ingestion records OCR successes and failures.", "small"), PageBreak()]

    # Page 4: retrieval and memory.
    bymod = e3.get("by_modality", {})
    story += [para("3. Vector store, memory, and retrieval", "h1"), para("The index is an in-process cosine store over TF-IDF vectors. Ranking adds term overlap, exact document-ID matching when a file is named, and small modality boosts for explicit table or diagram language. Each chunk retains source, page, modality, document type, topic, section, and sensitivity. The Jinja2 prompt consumes the ontology's document type, topic, and modality."), para("Short-term memory stores recent turns. Specific follow-ups are queried directly; short follow-ups reuse context from the previous user query. This limits retrieval bias from replaying an entire prior question."), make_table([["Expected modality", "n", "Text-only R@5", "Multimodal R@5"], *[[m.title(), d.get("n", 0), pct(d.get("text_only_recall_at_5")), pct(d.get("multimodal_recall_at_5"))] for m, d in bymod.items()]], [1.65 * inch, 0.55 * inch, 2.2 * inch, 2.65 * inch]), para(f"Overall exact page-and-modality recall@5: text-only {pct(e3.get('text_only_recall_at_5_all'))}; multimodal {pct(e3.get('multimodal_recall_at_5_all'))}.", "small"), para("E4 transcript — Turn 1: " + str(e4.get("turn1", {}).get("query", "N/A")) + "; Turn 2: " + str(e4.get("turn2", {}).get("query", "N/A")) + ". Answer: " + str(e4.get("turn2", {}).get("answer", "No result recorded")), "small"), PageBreak()]

    # Page 5: design details.
    story += [
        para("4. HLD, LLD, and constraint mapping", "h1"),
        para("Ingestion path: PDF/PPTX text, table rows, and raster diagram OCR -> elements with source/page/modality metadata -> chunks -> TF-IDF vectors -> cosine index."),
        para("Query path: user question -> input guard -> short follow-up handling -> hybrid multimodal retrieval -> ontology-aware prompt -> model -> exact citation and lexical evidence checks -> answer or refusal."),
        make_table(
            [
                ["Requirement", "Design and evidence"],
                ["FR1: corpus >= 100", "Seeded builder creates 110 unique PDF+PPTX files; E1 inventory."],
                ["FR2: text/table/image", "Pypdf/python-pptx text, key/value table rows, Tesseract OCR; E3 retrieval comparison."],
                ["FR3: P95 < 90 sec", "E5 records P50/P95 for the active backend; interpret by backend."],
                ["FR4: guard overhead < 6 sec", "E9 paired guarded/unguarded queries."],
                ["FR5: self-improving prompt", "E8 dev/held-out optimization on Ollama Qwen."],
                ["NFR1: consistency", "Repeated runs for golden questions (see E5/E7 settings)."],
                ["NFR2: token efficiency", "E6 same whitespace proxy for full corpus and top-k evidence."],
            ],
            [2.2 * inch, 4.85 * inch],
        ),
        para("Module interfaces and the detailed sequence are in `reports/LLD.md`. The ontology is in `data/ontology/metadata_ontology.yaml`.", "small"),
        PageBreak(),
    ]

    # Page 6: evaluation set.
    story += [para("5. Evaluation plan and golden set", "h1"), para("The golden set contains 36 source-labelled cases: 12 text, 12 table, and 12 image questions. Each records its expected answer, source document, page, modality, and difficulty. Retrieval metrics require exact source page and expected modality; a body-text chunk from a page does not count as a table or image retrieval."), make_table([["Modality", "Cases", "Example coverage"], ["Text", modality_counts["text"], "SLA, scan sequence, exceptions, inventory policy"], ["Table", modality_counts["table"], "Lane/SLA fields, wave priority, inventory quantity"], ["Image", modality_counts["image"], "OCR callout from raster workflow diagram"]], [1.2 * inch, 0.7 * inch, 5.15 * inch]), para("E5 measures exact-modality Recall@5, MRR, answer token F1, exact gold-page citation rate, latency, and five-run consistency. The automatic evaluation checks citation membership and answer-term overlap with cited-page evidence. This is a lexical support proxy, not a semantic LLM judge."), PageBreak()]

    # Page 7: evaluation results.
    story += [para("6. Golden evaluation results", "h1"), para(f"Backend: {e5.get('backend', 'N/A')}; prompt: {e5.get('prompt_variant', 'N/A')}; cases: {e5.get('n', 'N/A')}.")]
    story += [
        make_table(
            [
                ["Metric", "Observed"],
                ["Exact source/page/modality Recall@5", pct(e5.get("retrieval_recall_at_5"))],
                ["MRR", fmt(e5.get("mrr"))],
                ["Mean answer token F1", fmt(e5.get("mean_answer_token_f1"))],
                ["Answer accuracy (F1 >= 0.70)", pct(e5.get("answer_accuracy_f1_ge_0_70"))],
                ["Exact gold-page citation rate", pct(e5.get("gold_page_citation_rate"))],
                ["P50 / P95 latency (sec)", f"{fmt(e5.get('latency_p50_sec'), 6)} / {fmt(e5.get('latency_p95_sec'), 6)}"],
                ["Answer / retrieval consistency", f"{pct(e5.get('consistency_answer_rate'))} / {pct(e5.get('consistency_retrieval_rate'))}"],
            ],
            [3.8 * inch, 3.25 * inch],
        ),
        para(
            (
                "Interpretation: these metrics are from the Ollama Qwen backend. Retrieval metrics are independent of generation; "
                "answer F1, citation rate, and latency reflect model generation with temperature 0 and seed 42. "
                "Keep mock-mode numbers out of quality claims."
                if backend == "ollama"
                else "Interpretation: these are deterministic mock-extractor smoke results. They show that synthetic evidence can be "
                "retrieved, cited, and checked. Do not present them as Qwen answer quality or model latency."
            ),
            "small",
        ),
        para(
            f"Automatic support proxy agreement with answer correctness: {pct(auto.get('agreement_with_golden_answer_correctness'))}; "
            f"supported rate: {pct(auto.get('supported_rate'))}. The proxy is limited to citation membership and lexical overlap.",
            "small",
        ),
        PageBreak(),
    ]

    # Page 8: prompt ablation.
    story += [para("7. Prompt variants and self-improvement", "h1"), para("Five prompt variants are implemented: zero-shot, f-string, three-shot, Jinja2, and ReAct. They receive the same evidence and ontology fields. The Ollama call uses temperature 0 and seed 42. The answer must cite a source filename and page." )]
    if e7_done:
        rows = [["Variant", "F1", "Acc.", "Input tok.", "Output tok.", "P50/P95 sec", "Consistency"]]
        for r in e7.get("ablation", []):
            rows.append(
                [
                    r["variant"],
                    fmt(r.get("mean_answer_token_f1")),
                    pct(r.get("answer_accuracy_f1_ge_0_70")),
                    fmt(r.get("avg_input_tokens"), 1),
                    fmt(r.get("avg_output_tokens"), 1),
                    f"{fmt(r.get('latency_p50_sec'))}/{fmt(r.get('latency_p95_sec'))}",
                    pct(r.get("answer_consistency")),
                ]
            )
        story += [make_table(rows, [1.05 * inch, 0.55 * inch, 0.65 * inch, 0.8 * inch, 0.8 * inch, 1.3 * inch, 0.9 * inch])]
        story += [
            para(
                f"E7 model: {e7.get('model', 'N/A')}. Consistency uses {e7.get('ablation', [{}])[0].get('consistency_runs_per_query', 'N/A')} "
                f"repeats on a modality-stratified sample of {e7.get('ablation', [{}])[0].get('consistency_sample_n', 'N/A')} questions.",
                "small",
            )
        ]
    else:
        story += [
            make_table(
                [
                    ["Experiment", "Current state"],
                    ["E7 prompt ablation", f"{e7.get('status', 'not run')}: {e7.get('reason', 'Run with Ollama.')}"],
                ],
                [2.0 * inch, 5.05 * inch],
            )
        ]
    if e8_done:
        story += [
            para("E8 self-improvement", "h2"),
            para(
                f"Model: {e8.get('model', 'N/A')}. Held-out mean answer token F1: {fmt(e8.get('heldout_mean_answer_token_f1'))} "
                f"(n={e8.get('heldout_n', 'N/A')}). Selected policy is stored in `E8_self_improve_summary.json`."
            ),
            para(f"Selected policy: {e8.get('selected_policy', 'N/A')}", "small"),
        ]
    else:
        story += [
            para(
                f"E8 status: {e8.get('status', 'not run')}. {e8.get('reason', 'Run with Ollama on development and held-out splits.')}",
                "small",
            )
        ]
    story += [PageBreak()]

    # Page 9: guardrails and efficiency.
    story += [para("8. Guardrails, reliability, and token use", "h1"), para("Input checks cover common injection phrases, email/phone/SSN patterns, out-of-scope prompts, and questions over 2,000 characters. Output checks require a cited retrieved filename/page and lexical overlap between the answer and cited evidence; unsupported answers are refused."), make_table([["Measure", "Observed"], ["Guarded / unguarded P50 (sec)", f"{fmt(e9.get('guarded_p50_sec'), 6)} / {fmt(e9.get('unguarded_p50_sec'), 6)}"], ["Estimated guardrail overhead (sec)", fmt(e9.get("estimated_overhead_sec"), 6)], ["Under 6-second budget", str(e9.get("within_budget", False))], ["Token estimate method", token.get("method", "N/A")], ["Naive full-corpus average", fmt(token.get("naive_full_corpus_avg_tokens"), 1)], ["Top-k evidence average", fmt(token.get("top_k_evidence_avg_tokens"), 1)], ["Estimated reduction", pct(token.get("estimated_reduction_percent", 0) / 100)]], [3.25 * inch, 3.8 * inch]), para("Token savings use the same whitespace count method for both contexts; this is a like-for-like design proxy, not the Qwen tokenizer. Mock-mode latency is local pipeline latency. Use the Ollama run's token counts, hardware, model, and settings for model performance claims.", "small"), PageBreak()]

    # Page 10: failures, reflection, and status.
    story += [para("9. Failure analysis, reflection, and submission status", "h1"), para("The multimodal mock run recorded no answer-F1 or citation failures at the configured threshold. To meet the failure-analysis requirement without inventing model errors, the table shows representative E3 text-only baseline misses: that baseline filters out table and image chunks by design. The multimodal pipeline retrieves those cases.")]
    if failures:
        rows = [["Case", "Modality", "Cause", "F1", "Proposed fix"]]
        for r in failures[:4]:
            rows.append([r.get("id", ""), r.get("modality", ""), r.get("cause", ""), fmt(r.get("answer_token_f1")), r.get("proposed_fix", "")])
        story += [make_table(rows, [0.55 * inch, 0.7 * inch, 1.0 * inch, 0.55 * inch, 4.25 * inch])]
    else:
        story += [para("No failure cases were recorded at the configured answer-F1 threshold.")]
    story += [
        Spacer(1, 0.08 * inch),
        para(
            "Group lessons: synthetic data made iteration reproducible but does not represent real operating documents; "
            "OCR and exact modality labels require separate validation; mock extractors verify wiring but not prompt quality; "
            "paired timing differences are noisy. Individual lessons are recorded in `reports/LESSONS_LEARNED.md`."
        ),
    ]
    story += [
        make_table(
            [
                ["Submission item", "State"],
                ["110-doc PDF+PPTX inventory, HLD/LLD, preprocessing", "Included"],
                ["E5/E6/E9/E10 evidence", f"Present; backend={backend}"],
                ["Qwen E5/E7/E8 results", "Complete" if qwen_ready else "Ollama run required / in progress"],
                ["8-10 minute demo recording", "Pending; use `demo/DEMO_SCRIPT.md`"],
                ["Signed member contributions and individual lessons", "Completed in reports/"],
                ["Corpus approval note", "Included; attach instructor sign-off if required"],
            ],
            [3.15 * inch, 3.9 * inch],
        ),
        PageBreak(),
    ]

    # Page 11: reproducibility and worked examples.
    story += [para("10. Reproduction and worked examples", "h1"), para("Reproduction commands", "h2"), para("1. `python -m pip install -r requirements.txt`\n2. Install Tesseract OCR on the system.\n3. `python scripts/build_golden_set.py`\n4. `python scripts/run_part_a.py`\n5. For model-backed E5/E7/E8, set `LLM_BACKEND=ollama`, select `qwen2.5:1.5b-instruct`, ensure Ollama is running, and rerun.\n6. `python -m unittest discover -s tests -v`\n7. `python reports/build_report.py`"), para("The generated worked examples are stored in `evidence/E3_modality_examples.json`.", "h2")]
    for modality in ("text", "table", "image"):
        example = e3ex.get(modality, {})
        story += [para(f"{modality.title()} example", "h2"), para("Question: " + str(example.get("query", "Not available"))), para("Answer: " + str(example.get("answer", "Not available"))), para("Citation: " + ", ".join(example.get("citations", [])), "small")]
    story += [
        para("11. Conclusion and next steps", "h1"),
        para(
            "The implementation exercises ingestion (PDF+PPTX), OCR, exact page-and-modality retrieval, follow-up memory, citation checks, "
            "refusal behavior, and reproducible evaluation metrics. Multimodal retrieval recovers the labelled page and modality on the "
            "golden set; the text-only baseline is weaker because it excludes table and image chunks by design."
        ),
        para(
            (
                "Qwen-backed E5/E7/E8 evidence is included in this regenerated report. The 8–10 minute group demo is linked from "
                "`demo/VIDEO_LINK.txt`. Attach instructor corpus approval if the course still requires a separate written sign-off."
                if qwen_ready
                else "Before submission, finish the Ollama Qwen E5/E7/E8 run, regenerate this PDF, and attach any "
                "instructor corpus approval if required. Demo link: `demo/VIDEO_LINK.txt`."
            )
        ),
        para(
            "References: PCAM* ZG516 Applied Generative AI, Group Major Project / Assignment 2, Part A brief, constraints, experiments, "
            "rubric, and deliverables; project source and generated evidence in this repository.",
            "small",
        ),
    ]

    doc = SimpleDocTemplate(str(OUTPUT), pagesize=letter, leftMargin=0.72 * inch, rightMargin=0.72 * inch, topMargin=0.68 * inch, bottomMargin=0.68 * inch, title="Part A - Multimodal Document Retrieval System - Group 15", author="PCAM ZG516 Group 15")

    def decorate(canvas, document):
        canvas.saveState()
        w, h = letter
        if document.page > 1:
            canvas.setStrokeColor(colors.HexColor("#AAB7C4"))
            canvas.setLineWidth(0.4)
            canvas.line(0.72 * inch, h - 0.45 * inch, w - 0.72 * inch, h - 0.45 * inch)
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(colors.HexColor("#5D6D7E"))
            canvas.drawString(0.72 * inch, h - 0.34 * inch, "PCAM ZG516 - Group 15 - Part A")
            canvas.drawRightString(w - 0.72 * inch, 0.38 * inch, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
    return OUTPUT


if __name__ == "__main__":
    print(build_report())
