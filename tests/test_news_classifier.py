import pytest

from news.classifier import classify_article


@pytest.mark.parametrize(
    "title,body,expected",
    [
        ("Last-ball wicket seals cricket win", "The innings ended dramatically.", "sports"),
        ("Premier League football derby ends in draw", "A late goal saved a point.", "sports"),
        ("Sprinter wins Olympic medal", "Track championship final.", "sports"),
        ("Space drama film breaks box office", "The director praised the cast.", "entertainment"),
        ("Singer drops surprise album", "Eleven new songs on tour.", "entertainment"),
        ("Celebrity actor attends Oscar gala", "Red carpet interview.", "entertainment"),
        ("Parliament passes new policy bill", "The minister addressed the senate.", "current_affairs"),
        ("Rival airlines agree merger", "Stock and revenue outlook.", "current_affairs"),
        ("New semiconductor startup raises funds", "AI software breakthrough.", "current_affairs"),
        ("Local bakery opens second shop", "Fresh bread every morning.", "other"),
        ("Weather forecast for weekend", "Mild temperatures expected.", "other"),
    ],
)
def test_classify_article_categories(title: str, body: str, expected: str) -> None:
    res = classify_article(title=title, body_text=body)
    assert res.topic == expected


def test_conflicting_keywords_fallback_to_other() -> None:
    # 1 sports keyword (cricket) + 1 entertainment keyword (album) -> tie -> other
    res = classify_article(title="Cricket star releases debut album")
    assert res.topic == "other"
    assert res.method == "keyword_ambiguous_fallback"
