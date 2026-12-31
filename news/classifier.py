from __future__ import annotations

import re
from dataclasses import dataclass

from schemas.puzzle import TopicType

SECTION_MAP: dict[str, TopicType] = {
    "sport": "sports",
    "sports": "sports",
    "football": "sports",
    "cricket": "sports",
    "film": "entertainment",
    "music": "entertainment",
    "culture": "entertainment",
    "tv-and-radio": "entertainment",
    "stage": "entertainment",
    "politics": "current_affairs",
    "business": "current_affairs",
    "technology": "current_affairs",
    "tech": "current_affairs",
    "world": "current_affairs",
    "uk-news": "current_affairs",
    "us-news": "current_affairs",
}

TOPIC_KEYWORDS: dict[TopicType, tuple[str, ...]] = {
    "sports": (
        "cricket", "wicket", "innings", "test match", "odi", "ipl",
        "football", "soccer", "premier league", "champions league", "fifa", "goal",
        "tennis", "wimbledon", "olympics", "medal", "sprinter", "tournament", "championship",
    ),
    "entertainment": (
        "film", "movie", "cinema", "box office", "director", "actor", "actress", "trailer",
        "album", "singer", "song", "concert", "tour", "grammy", "oscar", "celebrity",
    ),
    "current_affairs": (
        "parliament", "election", "government", "minister", "president", "policy", "senate",
        "economy", "inflation", "central bank", "merger", "acquisition", "stock", "revenue",
        "ai", "artificial intelligence", "software", "semiconductor", "cybersecurity", "startup",
    ),
    "other": (),
}


@dataclass
class ClassificationResult:
    topic: TopicType
    method: str


def classify_article(
    title: str,
    body_text: str | None = None,
    provider_section: str | None = None,
) -> ClassificationResult:
    if provider_section:
        sec_key = provider_section.strip().lower()
        if sec_key in SECTION_MAP:
            return ClassificationResult(
                topic=SECTION_MAP[sec_key],
                method=f"provider_section:{sec_key}",
            )

    text = f"{title} {body_text or ''}".lower()
    scores: dict[TopicType, int] = {"sports": 0, "entertainment": 0, "current_affairs": 0, "other": 0}

    for topic, keywords in TOPIC_KEYWORDS.items():
        if topic == "other":
            continue
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", text):
                scores[topic] += 1

    ranked = sorted(
        ((t, s) for t, s in scores.items() if t != "other"),
        key=lambda x: x[1],
        reverse=True,
    )
    top_topic, top_score = ranked[0]
    second_score = ranked[1][1]

    # Require at least 1 strong match and no tie at the top
    if top_score == 0 or top_score == second_score:
        return ClassificationResult(topic="other", method="keyword_ambiguous_fallback")

    return ClassificationResult(topic=top_topic, method="keyword_match")
