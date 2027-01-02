from __future__ import annotations

import re

from schemas.news import NewsArticle

UPSETTING_PATTERNS = re.compile(
    r"\b("
    r"murder|murdered|murders|manslaughter|homicide|"
    r"killed|killing|killings|fatal|fatally|"
    r"death toll|dead body|died after|dies aged|found dead|"
    r"shooting|stabbing|stabbed|gunman|massacre|"
    r"rape|sexual assault|abuse victim|child abuse|"
    r"suicide|bombing|airstrike|airstrikes|slaughter|"
    r"crime victim|victims|hostage"
    r")\b",
    re.IGNORECASE,
)


def is_distressing_article(article: NewsArticle) -> bool:
    """Return True if an article headline or lead strongly suggests crime victims, deaths, or violence."""
    if UPSETTING_PATTERNS.search(article.title) or UPSETTING_PATTERNS.search(article.headline):
        return True
    return False


def is_distressing_text(text: str) -> bool:
    return bool(UPSETTING_PATTERNS.search(text))


def filter_enjoyable_articles(articles: list[NewsArticle]) -> list[NewsArticle]:
    """Exclude articles about crime victims, deaths, and violent incidents."""
    return [a for a in articles if not is_distressing_article(a)]
