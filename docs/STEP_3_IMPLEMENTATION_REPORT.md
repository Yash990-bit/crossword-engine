# Step 3 Implementation Report

## 1. Provider Selection Rationale
- **Selected Primary Provider:** The Guardian Open Platform (`https://content.guardianapis.com/search`).
- **Why:** Supports explicit historical date queries (`from-date` / `to-date`), returns authoritative `webPublicationDate` ISO-8601 timestamps, `webTitle`, `webUrl`, `sectionId`, and `fields.bodyText` without paywall scraping.
- **Limitations:** Primarily UK/global English coverage; requires `GUARDIAN_API_KEY` in the environment.

## 2. Implemented Modules
- `schemas/news.py`: `NewsArticle`, `RejectedArticle`, `NewsDayBundle`, `CollectionReport` (all `ConfigDict(extra="forbid")`).
- `news/config.py`: `NewsConfig` reading `GUARDIAN_API_KEY` from environment.
- `news/providers/base.py` & `news/providers/guardian.py`: `NewsProvider` ABC and `GuardianProvider` with pagination, `Retry-After` handling, exponential backoff, and no retry on 401/403.
- `news/extractor.py`: `extract_from_html` and `fetch_and_extract` (JSON-LD `datePublished`, Open Graph, paragraph filtering, paywall/block detection).
- `news/date_verifier.py`: `verify_publication_date` enforcing `article.published_date == requested_news_date`.
- `news/classifier.py`: `classify_article` mapping provider sections + deterministic keyword rules into `sports`, `entertainment`, `current_affairs`, `other`.
- `news/deduplicator.py`: `canonicalize_url` (strips tracking params/fragments) and `deduplicate_articles`.
- `news/collector.py`: `NewsCollector` orchestrating fetch → date check → extraction → classification → deduplication → `NewsDayBundle` + `CollectionReport`.
- `news/storage.py`: `NewsStorage` with atomic UTF-8 JSON writes and overwrite protection.
- `news/cli.py`: `python -m news.cli collect --date YYYY-MM-DD`.

## 3. Test Results & Live Integration Status
- **Unit & Regression Tests:** `80 passed in 0.20s` (40 Step 2 + 40 Step 3 offline fixture/mocked tests).
- **Original Validator:** `PASS sample_puzzle.json` (exit code `0`).
- **Live Integration Status:** `BLOCKED` (no `GUARDIAN_API_KEY` configured in environment; live API call not executed).
