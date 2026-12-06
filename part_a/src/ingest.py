from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from pypdf import PdfReader
from pptx import Presentation

from .config import CORPUS_DIR, INVENTORY_DIR, PART_A_ROOT


@dataclass
class Element:
    doc_id: str
    source: str
    page: int
    modality: str
    document_type: str
    topic: str
    section: str
    text: str
    sensitivity: str = "public_synthetic"


def _parse_header_meta(text: str) -> tuple[str, str]:
    doc_type = "reference"
    topic = "system_overview"
    m_type = re.search(r"Type:\s*(\w+)", text)
    m_topic = re.search(r"Topic:\s*([a-z_]+)", text)
    if m_type:
        doc_type = m_type.group(1).strip()
    if m_topic:
        topic = m_topic.group(1).strip()
    return doc_type, topic


def _fact_lines(text: str) -> list[str]:
    lines = []
    for raw in re.split(r"[\n\r]+|(?<=\.)\s+|•", text):
        line = raw.strip(" \t•|-")
        if len(line) < 25:
            continue
        if any(x in line.lower() for x in ("synthetic wes handbook", "key facts", "type:", "topic:", "procedure")):
            continue
        lines.append(line)
    return lines


def _split_modalities(page_text: str) -> list[tuple[str, str, str]]:
    """Return list of (modality, section, text)."""
    chunks: list[tuple[str, str, str]] = []
    if not page_text or not page_text.strip():
        return chunks

    lower = page_text.lower()
    if "figure:" in lower or "diagram callout" in lower or "image modality" in lower:
        for line in _fact_lines(page_text):
            chunks.append(("image", "diagram", line))
        if not chunks:
            chunks.append(("image", "diagram", page_text.strip()))
        return chunks

    if "reference table" in lower:
        if "Reference table" in page_text:
            pre, _, rest = page_text.partition("Reference table")
            for line in _fact_lines(pre):
                chunks.append(("text", "body", line))
            table_lines = [line.strip() for line in rest.splitlines() if "|" in line]
            if table_lines:
                headers = [cell.strip() for cell in table_lines[0].split("|")]
                for row in table_lines[1:]:
                    values = [cell.strip() for cell in row.split("|")]
                    if len(values) == len(headers):
                        normalized = "; ".join(f"{header}={value}" for header, value in zip(headers, values))
                    else:
                        normalized = row
                    chunks.append(("table", "reference_table", normalized))
        else:
            chunks.append(("table", "reference_table", page_text.strip()))
        return chunks

    for line in _fact_lines(page_text):
        chunks.append(("text", "body", line))
    if not chunks:
        chunks.append(("text", "body", page_text.strip()))
    return chunks


def _extract_pptx_slide_text(slide) -> str:
    parts: list[str] = []
    for shape in slide.shapes:
        if getattr(shape, "has_text_frame", False):
            text = shape.text_frame.text.strip()
            if text:
                parts.append(text)
        if getattr(shape, "has_table", False):
            rows = []
            for row in shape.table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                rows.append(" | ".join(cells))
            if rows:
                parts.append("Reference table\n" + "\n".join(rows))
    return "\n".join(parts)


def _tesseract_bin() -> str | None:
    found = shutil.which("tesseract")
    if found:
        return found
    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path.home() / r"AppData\Local\Programs\Tesseract-OCR\tesseract.exe",
    ]
    for path in candidates:
        if path.is_file():
            return str(path)
    return None


def ingest_corpus(corpus_dir: Path | None = None) -> list[Element]:
    corpus_dir = corpus_dir or CORPUS_DIR
    inventory_path = INVENTORY_DIR / "inventory.json"
    inv = json.loads(inventory_path.read_text(encoding="utf-8")) if inventory_path.exists() else {"documents": []}
    meta_by_file = {d["filename"]: d for d in inv.get("documents", [])}

    elements: list[Element] = []
    tesseract = _tesseract_bin()
    ocr_available = tesseract is not None
    n_ocr_images = 0
    n_ocr_failed = 0
    n_pdf = 0
    n_pptx = 0

    for pdf_path in sorted(corpus_dir.glob("*.pdf")):
        n_pdf += 1
        meta = meta_by_file.get(pdf_path.name, {})
        doc_id = meta.get("doc_id", pdf_path.stem)
        reader = PdfReader(str(pdf_path))
        for page_idx, page in enumerate(reader.pages, start=1):
            raw = page.extract_text() or ""
            doc_type, topic = _parse_header_meta(raw)
            doc_type = meta.get("document_type", doc_type)
            topic = meta.get("topic", topic)
            for modality, section, text in _split_modalities(raw):
                elements.append(
                    Element(
                        doc_id=doc_id,
                        source=pdf_path.name,
                        page=page_idx,
                        modality=modality,
                        document_type=doc_type,
                        topic=topic,
                        section=section,
                        text=text,
                    )
                )

        image_ref = meta.get("image_path")
        if image_ref:
            image_path = Path(image_ref)
            if not image_path.is_absolute():
                image_path = PART_A_ROOT / image_path
            if ocr_available and image_path.is_file():
                try:
                    proc = subprocess.run(
                        [tesseract, str(image_path), "stdout", "--psm", "6"],
                        check=False,
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    ocr_text = proc.stdout.strip()
                    if proc.returncode == 0 and ocr_text:
                        elements.append(
                            Element(
                                doc_id=doc_id,
                                source=pdf_path.name,
                                page=2,
                                modality="image",
                                document_type=meta.get("document_type", "diagram_sheet"),
                                topic=meta.get("topic", "system_overview"),
                                section="diagram_ocr",
                                text=ocr_text,
                            )
                        )
                        n_ocr_images += 1
                    else:
                        n_ocr_failed += 1
                except (OSError, subprocess.TimeoutExpired):
                    n_ocr_failed += 1
            else:
                n_ocr_failed += 1

    for pptx_path in sorted(corpus_dir.glob("*.pptx")):
        n_pptx += 1
        meta = meta_by_file.get(pptx_path.name, {})
        doc_id = meta.get("doc_id", pptx_path.stem)
        presentation = Presentation(str(pptx_path))
        for page_idx, slide in enumerate(presentation.slides, start=1):
            raw = _extract_pptx_slide_text(slide)
            doc_type, topic = _parse_header_meta(raw)
            doc_type = meta.get("document_type", doc_type)
            topic = meta.get("topic", topic)
            for modality, section, text in _split_modalities(raw):
                elements.append(
                    Element(
                        doc_id=doc_id,
                        source=pptx_path.name,
                        page=page_idx,
                        modality=modality,
                        document_type=doc_type,
                        topic=topic,
                        section=section,
                        text=text,
                    )
                )

    out = INVENTORY_DIR / "elements.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for el in elements:
            f.write(json.dumps(asdict(el), ensure_ascii=False) + "\n")

    stats = {
        "n_elements": len(elements),
        "n_text": sum(1 for e in elements if e.modality == "text"),
        "n_table": sum(1 for e in elements if e.modality == "table"),
        "n_image": sum(1 for e in elements if e.modality == "image"),
        "n_docs": len({e.doc_id for e in elements}),
        "n_pdf": n_pdf,
        "n_pptx": n_pptx,
        "ocr_engine": "tesseract" if ocr_available else None,
        "n_ocr_images": n_ocr_images,
        "n_ocr_failed": n_ocr_failed,
    }
    (INVENTORY_DIR / "ingestion_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return elements
