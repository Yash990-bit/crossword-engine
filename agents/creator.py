from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone

from agents.candidate_ranker import rank_candidates
from agents.content_filter import filter_enjoyable_articles, is_distressing_text
from agents.grounding import normalize_answer_token, verify_candidate_grounding
from agents.llm.base import LLMConfig, LLMError, LLMProvider
from agents.llm.response_parser import parse_extraction_response
from agents.prompts.answer_extraction import SYSTEM_PROMPT, build_extraction_prompt
from schemas.candidates import CandidatePool, CandidateSource, CrosswordCandidate, Evidence
from schemas.news import NewsDayBundle
from schemas.policy import CreatorPolicy


@dataclass
class GenerationResult:
    status: str  # "success" | "insufficient_candidates" | "failed"
    pool: CandidatePool | None
    rejection_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class CreatorAgent:
    def __init__(
        self,
        llm: LLMProvider,
        config: LLMConfig | None = None,
        target_pool_size: int = 20,
        max_extraction_rounds: int = 3,
    ) -> None:
        self.llm = llm
        self.config = config or LLMConfig()
        self.target_pool_size = target_pool_size
        self.max_extraction_rounds = max_extraction_rounds

    def generate_candidates(
        self,
        bundle: NewsDayBundle,
        policy: CreatorPolicy,
    ) -> GenerationResult:
        if not bundle.articles:
            return GenerationResult(
                status="failed",
                pool=None,
                warnings=["NewsDayBundle contains 0 articles"],
            )

        # Skip crime victims, deaths, and distressing articles when enough enjoyable ones exist
        enjoyable = filter_enjoyable_articles(bundle.articles)
        working_articles = enjoyable if len(enjoyable) >= 8 else bundle.articles
        articles_by_id = {a.article_id: a for a in working_articles}

        accepted: list[CrosswordCandidate] = []
        rejection_reasons: list[str] = []
        seen_rejection_keys: set[str] = set()
        seen_answers: set[str] = set()
        seen_articles: set[str] = set()
        last_err: str | None = None
        any_llm_success = False
        enforce_one_per_article = len(working_articles) >= 8

        def _record_rejection(msg: str) -> None:
            if msg not in seen_rejection_keys:
                seen_rejection_keys.add(msg)
                rejection_reasons.append(msg)

        for round_idx in range(self.max_extraction_rounds):
            if len(accepted) >= self.target_pool_size:
                break

            remaining = max(8, self.target_pool_size - len(accepted))
            user_prompt = build_extraction_prompt(
                working_articles,
                policy,
                max_article_chars=self.config.max_article_chars,
                candidate_limit=min(self.config.candidate_limit, remaining + 6),
                exclude_answers=seen_answers if seen_answers else None,
            )

            parsed = None
            for _ in range(self.config.max_retries + 1):
                try:
                    raw = self.llm.generate_structured(SYSTEM_PROMPT, user_prompt)
                    parsed = parse_extraction_response(raw)
                    break
                except LLMError as exc:
                    last_err = str(exc)

            if parsed is None:
                if not any_llm_success:
                    return GenerationResult(
                        status="failed",
                        pool=None,
                        warnings=[f"LLM extraction failed: {last_err}"],
                    )
                break

            any_llm_success = True
            added_this_round = 0

            for item in parsed.candidates:
                norm_ans = normalize_answer_token(item.answer)
                if norm_ans in seen_answers:
                    if round_idx == 0:
                        _record_rejection(f"{norm_ans}: duplicate_answer")
                    continue

                if is_distressing_text(item.clue) or is_distressing_text(item.evidence_quote):
                    _record_rejection(f"{norm_ans}: distressing_content")
                    continue

                article = articles_by_id.get(item.article_id)
                if enforce_one_per_article and article is not None and article.article_id in seen_articles:
                    # Only skip duplicates from same article if we have plenty of articles left
                    if len(working_articles) - len(seen_articles) >= max(0, 8 - len(accepted)):
                        _record_rejection(f"{norm_ans}: one_word_per_article")
                        continue

                grounding = verify_candidate_grounding(
                    answer=norm_ans,
                    original_form=item.original_form,
                    clue=item.clue,
                    evidence_quote=item.evidence_quote,
                    evidence_scope=item.evidence_scope,
                    article=article,
                )
                if not grounding.grounded or article is None:
                    for r in grounding.reasons:
                        _record_rejection(f"{norm_ans}: {r}")
                    continue

                try:
                    cand = CrosswordCandidate(
                        candidate_id=f"cand-{len(accepted) + 1:03d}",
                        answer=norm_ans,
                        original_form=item.original_form.strip(),
                        clue=item.clue.strip(),
                        topic=article.topic,
                        source=CandidateSource(
                            article_id=article.article_id,
                            title=article.title,
                            url=article.url,
                            published_date=article.published_date,
                            source_name=article.source_name,
                        ),
                        evidence=Evidence(
                            evidence_quote=item.evidence_quote.strip(),
                            evidence_scope=item.evidence_scope,
                        ),
                        word_length=len(norm_ans),
                        word_familiarity=policy.difficulty.word_familiarity,
                        clue_directness=policy.difficulty.clue_directness,
                        clue_specificity=policy.difficulty.clue_specificity,
                        grounding_status="grounded",
                    )
                except Exception as exc:
                    rejection_reasons.append(f"{norm_ans}: schema_error:{exc}")
                    continue

                seen_answers.add(norm_ans)
                seen_articles.add(article.article_id)
                accepted.append(cand)
                added_this_round += 1

            # Stop early if a follow-up call produced no new verified candidates
            if round_idx > 0 and added_this_round == 0:
                break

        ranked = rank_candidates(accepted, policy)
        topic_dist = dict(Counter(c.topic for c in ranked))
        warnings: list[str] = []
        status = "success"
        if len(ranked) < self.config.min_viable_candidates:
            status = "insufficient_candidates"
            warnings.append(
                f"Only {len(ranked)} grounded candidates (minimum viable: {self.config.min_viable_candidates})"
            )

        pool = CandidatePool(
            pool_id=f"pool-{bundle.news_date.isoformat()}",
            news_date=bundle.news_date,
            created_at=datetime.now(timezone.utc),
            policy_revision=policy.metadata.revision,
            candidates=ranked,
            total_candidates=len(ranked) + len(rejection_reasons),
            accepted_candidates=len(ranked),
            rejected_candidates=len(rejection_reasons),
            topic_distribution=topic_dist,
            generation_metadata={
                "llm_provider": self.llm.name,
                "llm_model": self.config.model,
                "source_articles": len(working_articles),
                "filtered_out_articles": len(bundle.articles) - len(working_articles),
            },
            warnings=warnings,
        )
        return GenerationResult(
            status=status,
            pool=pool,
            rejection_reasons=rejection_reasons,
            warnings=warnings,
        )
