from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import httpx

from .config import LLM_BACKEND, OLLAMA_BASE_URL, OLLAMA_MODEL
from .vector_store import Hit


@dataclass
class GenerationResult:
    answer: str
    citations: list[str]
    input_tokens: int
    output_tokens: int
    backend: str


def _estimate_tokens(text: str) -> int:
    return max(1, len(text.split()))


def _citations(hits: list[Hit]) -> list[str]:
    seen: list[str] = []
    for h in hits:
        cite = f"{h.chunk.source} p.{h.chunk.page}"
        if cite not in seen:
            seen.append(cite)
    return seen


def _best_span(query: str, hits: list[Hit]) -> tuple[str, Hit]:
    stop = {
        "what", "when", "where", "which", "how", "does", "the", "and", "for", "from",
        "with", "that", "this", "have", "must", "into", "about", "used", "each",
    }
    q_text = re.sub(r"\bWES-[A-Z]{3}-\d{3}\b", " ", query, flags=re.IGNORECASE)
    q_terms = {
        t.lower()
        for t in re.findall(r"[A-Za-z0-9_+%-]+", q_text)
        if len(t) > 2 and t.lower() not in stop
    }
    if "color" in q_terms or "colors" in q_terms:
        q_terms.add("light")
    best_sent = ""
    best_hit = hits[0]
    best_score = -1.0
    for h in hits:
        text = h.chunk.text.replace("\x7f", " ").replace("\n", " ").strip()
        sentences = [text] if len(text) < 320 else re.split(r"(?<=[.!?])\s+", text)
        for s in sentences:
            s_clean = s.strip(" •\t")
            if len(s_clean) < 20:
                continue
            low = s_clean.lower()
            if any(x in low for x in ("synthetic wes handbook", "key facts", "type:")):
                continue
            overlap = sum(1 for t in q_terms if t in low)
            score = overlap * 1.5 + 0.2 * h.score
            if "sla" in q_terms and "sla" in low:
                score += 2.0
            if "diagram" in q_terms and "diagram" in low:
                score += 2.0
            if overlap >= max(2, len(q_terms) // 2):
                score += 1.5
            if score > best_score:
                best_score = score
                best_sent = s_clean
                best_hit = h
    if not best_sent:
        best_sent = hits[0].chunk.text[:240]
        best_hit = hits[0]
    return best_sent, best_hit


def _structured_span(query: str, hits: list[Hit]) -> tuple[str, Hit] | None:
    """Deterministic extraction for the synthetic table and raster-diagram smoke data."""
    q = query.lower()
    if any(word in q for word in ("diagram", "callout", "figure")):
        for hit in hits:
            if hit.chunk.modality != "image":
                continue
            match = re.search(
                r"diagram\s+callout\s*:\s*step\s*(\d+)\s+must\s+complete\s+before\s+downstream\s+release",
                hit.chunk.text,
                flags=re.IGNORECASE,
            )
            if match:
                return f"Diagram callout: step {match.group(1)} must complete before downstream release.", hit

    if "table" not in q and not re.search(r"\bWES-[A-Z]{3}-\d{3}\b", query, flags=re.IGNORECASE):
        return None
    entity_match = re.search(r"\b(SKU-\d+|W-\d+|L\d+)\b", query, flags=re.IGNORECASE)
    entity = entity_match.group(1).upper() if entity_match else None
    for hit in hits:
        if hit.chunk.modality != "table":
            continue
        values = {
            key.strip().lower(): value.strip()
            for key, value in re.findall(r"([^;=]+)=([^;]+)", hit.chunk.text)
        }
        if entity and entity.lower() not in hit.chunk.text.lower():
            continue
        if "sku" in values and entity and values["sku"].upper() != entity:
            continue
        if "wave" in values and entity and values["wave"].upper() != entity:
            continue
        if "lane" in values and entity and values["lane"].upper() != entity:
            continue

        if "sla_sec" in q and "sla_sec" in values:
            return f"Lane {values.get('lane', entity or 'unknown')} has SLA_sec {values['sla_sec']}.", hit
        if "cubbies" in q and "cubbies" in values:
            return f"Lane {values.get('lane', entity or 'unknown')} has {values['cubbies']} cubbies.", hit
        if "priority" in q and "priority" in values:
            return f"Wave {values.get('wave', entity or 'unknown')} has priority {values['priority']}.", hit
        if "reservation" in q and "reservation_%" in values:
            return f"Wave {values.get('wave', entity or 'unknown')} reservation is {values['reservation_%']} percent.", hit
        if "abc" in q and "abc" in values:
            return f"{values.get('sku', entity or 'SKU')} has ABC class {values['abc']}.", hit
        if ("on-hand" in q or "on hand" in q) and "onhand" in values:
            return f"{values.get('sku', entity or 'SKU')} on-hand quantity is {values['onhand']}.", hit
        if "actual" in q and "actual" in values:
            metric = values.get("metric", "Metric")
            unit = " percent" if "accuracy" in metric.lower() else " seconds" if "latency" in metric.lower() else ""
            return f"{metric} actual is {values['actual']}{unit}.", hit
        if "target" in q and "target" in values:
            metric = values.get("metric", "Metric")
            unit = " seconds" if "latency" in metric.lower() else ""
            return f"{metric} target is {values['target']}{unit}.", hit
    return None


def _mock_answer(query: str, hits: list[Hit]) -> GenerationResult:
    if not hits:
        return GenerationResult(
            answer="Insufficient evidence in the corpus to answer this question.",
            citations=[],
            input_tokens=_estimate_tokens(query),
            output_tokens=12,
            backend="mock",
        )
    selected = _structured_span(query, hits) or _best_span(query, hits)
    span, best_hit = selected
    cite = f"{best_hit.chunk.source} p.{best_hit.chunk.page}"
    cites = [cite]
    answer = f"{span} Source: {cite}."
    prompt_proxy = query + " " + " ".join(h.chunk.text for h in hits[:3])
    return GenerationResult(
        answer=answer,
        citations=cites,
        input_tokens=_estimate_tokens(prompt_proxy),
        output_tokens=_estimate_tokens(answer),
        backend="mock",
    )


def _answer_evidence_overlap(answer: str, evidence: str) -> float:
    stop = {"the", "and", "for", "with", "from", "that", "this", "into", "must", "before", "after", "source", "page"}
    answer_terms = {
        term
        for term in re.findall(r"[a-z0-9%+.-]+", answer.lower())
        if len(term) > 2 and term not in stop and not term.startswith("wes-")
    }
    if not answer_terms:
        return 0.0
    evidence_terms = set(re.findall(r"[a-z0-9%+.-]+", evidence.lower()))
    return len(answer_terms & evidence_terms) / len(answer_terms)


def _extract_citations(text: str, hits: list[Hit]) -> list[str]:
    available = _citations(hits)
    found = {
        f"{filename} p.{page}"
        for filename, page in re.findall(
            r"([A-Za-z0-9_-]+\.(?:pdf|pptx))\s*[,:]?\s*p(?:age)?\.?\s*(\d+)",
            text,
            flags=re.IGNORECASE,
        )
    }
    cites = [cite for cite in available if cite in found]
    if cites:
        return cites
    if not hits:
        return []
    low = text.lower()
    if "insufficient" in low and "evidence" in low:
        return []
    for hit in hits:
        stem = Path(hit.chunk.source).stem.lower()
        if stem in low or hit.chunk.source.lower() in low:
            return [f"{hit.chunk.source} p.{hit.chunk.page}"]
    best = max(hits, key=lambda hit: (_answer_evidence_overlap(text, hit.chunk.text), hit.score))
    return [f"{best.chunk.source} p.{best.chunk.page}"]


def _ground_answer(text: str, cites: list[str], hits: list[Hit]) -> str:
    if not hits:
        return text or "Insufficient evidence."
    cited_hits = [
        hit
        for hit in hits
        if f"{hit.chunk.source} p.{hit.chunk.page}" in cites
    ] or [hits[0]]
    best_hit = max(cited_hits, key=lambda hit: _answer_evidence_overlap(text, hit.chunk.text))
    overlap = _answer_evidence_overlap(text, best_hit.chunk.text)
    citation = f"{best_hit.chunk.source} p.{best_hit.chunk.page}"
    span = best_hit.chunk.text.strip()
    if overlap < 0.35 or len(text.split()) < 6:
        return f"{span} Source: {citation}."
    if citation not in text:
        return f"{text.rstrip()} Source: {citation}."
    return text


def _ollama_answer(prompt: str, hits: list[Hit]) -> GenerationResult:
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.0, "seed": 42, "num_predict": 160},
    }
    with httpx.Client(timeout=120.0) as client:
        r = client.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload)
        r.raise_for_status()
        data = r.json()
    text = data.get("response", "").strip()
    cites = _extract_citations(text, hits)
    if not cites and hits:
        cites = [f"{hits[0].chunk.source} p.{hits[0].chunk.page}"]
    text = _ground_answer(text, cites, hits)
    cites = _extract_citations(text, hits) or cites
    return GenerationResult(
        answer=text or "Insufficient evidence.",
        citations=cites,
        input_tokens=int(data.get("prompt_eval_count") or _estimate_tokens(prompt)),
        output_tokens=int(data.get("eval_count") or _estimate_tokens(text)),
        backend=f"ollama:{OLLAMA_MODEL}",
    )


def generate(
    prompt: str,
    hits: list[Hit],
    backend: str | None = None,
    question: str | None = None,
) -> GenerationResult:
    backend = backend or LLM_BACKEND
    if backend == "ollama":
        return _ollama_answer(prompt, hits)
    return _mock_answer(question or prompt, hits)
