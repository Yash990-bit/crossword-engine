from __future__ import annotations

import re
from dataclasses import dataclass

from schemas.candidates import EvidenceScope
from schemas.news import NewsArticle


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_answer_token(text: str) -> str:
    return re.sub(r"[^A-Z]", "", text.upper())


@dataclass
class GroundingResult:
    grounded: bool
    reasons: list[str]


def verify_candidate_grounding(
    answer: str,
    original_form: str,
    clue: str,
    evidence_quote: str,
    evidence_scope: EvidenceScope,
    article: NewsArticle | None,
) -> GroundingResult:
    reasons: list[str] = []

    if article is None:
        return GroundingResult(grounded=False, reasons=["source_article_not_in_bundle"])

    norm_answer = normalize_answer_token(answer)
    if len(norm_answer) < 3 or len(norm_answer) > 9:
        reasons.append("invalid_answer_length")

    norm_clue = re.sub(r"[^a-z]", "", clue.lower())
    if norm_answer and norm_answer.lower() in norm_clue:
        reasons.append("clue_contains_answer")

    if evidence_scope == "full_text":
        if article.full_text_status != "extracted" or not article.full_text:
            reasons.append("full_text_unavailable_for_scope")
            source_text = ""
        else:
            source_text = article.full_text
    else:
        source_text = article.headline

    norm_source = normalize_whitespace(source_text).lower()
    norm_quote = normalize_whitespace(evidence_quote).lower()
    if not norm_quote or norm_quote not in norm_source:
        reasons.append("evidence_quote_not_found_in_source")

    norm_quote_alpha = normalize_answer_token(evidence_quote)
    if norm_answer and norm_answer not in norm_quote_alpha:
        reasons.append("answer_not_supported_by_evidence")

    return GroundingResult(grounded=len(reasons) == 0, reasons=reasons)
