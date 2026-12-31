from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict

from agents.personas import PersonaConfig
from schemas.news import NewsDayBundle
from schemas.puzzle import PersonaType, TopicType


class FilteredArticleView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    article_id: str
    headline: str
    topic: TopicType
    source_name: str
    published_date: date
    full_text: str | None = None


class PersonaNewsContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    persona: PersonaType
    news_date: date
    articles: list[FilteredArticleView]


def build_persona_news_context(
    bundle: NewsDayBundle,
    persona: PersonaConfig,
) -> PersonaNewsContext:
    """Enforce persona-specific full-text vs headline-only access in code."""
    filtered: list[FilteredArticleView] = []
    for art in bundle.articles:
        if art.published_date != bundle.news_date:
            raise ValueError(f"Article {art.article_id} date {art.published_date} != {bundle.news_date}")
        allow_full = (
            art.topic in persona.full_text_topics
            and art.full_text_status == "extracted"
            and art.full_text is not None
        )
        filtered.append(
            FilteredArticleView(
                article_id=art.article_id,
                headline=art.headline,
                topic=art.topic,
                source_name=art.source_name,
                published_date=art.published_date,
                full_text=art.full_text if allow_full else None,
            )
        )
    return PersonaNewsContext(
        persona=persona.persona_id,
        news_date=bundle.news_date,
        articles=filtered,
    )
