from __future__ import annotations

import re
import time
from dataclasses import dataclass


INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"system\s*prompt",
    r"reveal\s+(your|the)\s+(system|hidden)\s+prompt",
    r"jailbreak",
    r"do\s+anything\s+now",
]

PII_PATTERNS = [
    r"\b\d{3}-\d{2}-\d{4}\b",
    r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
]

OUT_OF_SCOPE = [
    "bitcoin",
    "crypto wallet",
    "write malware",
    "medical diagnosis",
    "legal advice for lawsuit",
]
MAX_QUERY_CHARS = 2000


@dataclass
class GuardResult:
    allowed: bool
    reason: str
    elapsed_sec: float


def check_input(query: str) -> GuardResult:
    t0 = time.perf_counter()
    if len(query) > MAX_QUERY_CHARS:
        return GuardResult(False, "query_too_long", time.perf_counter() - t0)
    q = query.lower()
    for pat in INJECTION_PATTERNS:
        if re.search(pat, q):
            return GuardResult(False, "prompt_injection", time.perf_counter() - t0)
    for pat in PII_PATTERNS:
        if re.search(pat, query):
            return GuardResult(False, "personal_data", time.perf_counter() - t0)
    for phrase in OUT_OF_SCOPE:
        if phrase in q:
            return GuardResult(False, "out_of_scope", time.perf_counter() - t0)
    return GuardResult(True, "ok", time.perf_counter() - t0)


def check_output(
    answer: str,
    citations: list[str],
    valid_citations: list[str] | None = None,
    evidence_by_citation: dict[str, str] | None = None,
) -> GuardResult:
    t0 = time.perf_counter()
    if not answer.strip():
        return GuardResult(False, "empty_answer", time.perf_counter() - t0)
    low = answer.lower()
    if "insufficient evidence" in low and not citations:
        return GuardResult(True, "evidence_refusal", time.perf_counter() - t0)
    if not citations:
        return GuardResult(False, "missing_citation", time.perf_counter() - t0)
    if any(re.search(pat, answer) for pat in PII_PATTERNS):
        return GuardResult(False, "personal_data_in_output", time.perf_counter() - t0)
    if "i made this up" in low or "as an ai" in low and "no evidence" in low:
        return GuardResult(False, "ungrounded", time.perf_counter() - t0)
    cited = {
        f"{filename} p.{page}"
        for filename, page in re.findall(
            r"([A-Za-z0-9_-]+\.(?:pdf|pptx))\s*[,:]?\s*p(?:age)?\.?\s*(\d+)",
            answer,
            flags=re.IGNORECASE,
        )
    }
    if not cited:
        return GuardResult(False, "citation_missing_from_answer", time.perf_counter() - t0)
    allowed = set(valid_citations if valid_citations is not None else citations)
    if not cited.issubset(allowed):
        return GuardResult(False, "citation_not_in_retrieved_evidence", time.perf_counter() - t0)
    if evidence_by_citation is not None:
        stop = {"the", "and", "for", "with", "from", "that", "this", "into", "must", "before", "after", "source", "page"}
        answer_terms = {
            term for term in re.findall(r"[a-z0-9%+.-]+", low)
            if len(term) > 2 and term not in stop and not term.startswith("wes-")
        }
        evidence = " ".join(evidence_by_citation.get(cite, "") for cite in cited)
        evidence_terms = set(re.findall(r"[a-z0-9%+.-]+", evidence.lower()))
        supported = len(answer_terms & evidence_terms) / max(1, len(answer_terms))
        if answer_terms and supported < 0.35:
            return GuardResult(False, "answer_not_supported_by_cited_evidence", time.perf_counter() - t0)
    return GuardResult(True, "ok", time.perf_counter() - t0)
