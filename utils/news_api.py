"""Global news collection from the GDELT DOC 2.0 API (no API key required)."""

from __future__ import annotations

import html
import re
import time
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import urlparse

import requests
import streamlit as st

GDELT_ENDPOINT = "https://api.gdeltproject.org/api/v2/doc/doc"
REQUEST_TIMEOUT = 25

TOPICS: Tuple[str, ...] = (
    "NVIDIA",
    "Artificial Intelligence",
    "GPU",
    "Semiconductor",
    "Data Center",
    "AMD",
    "US-China Trade War",
    "US Export Restrictions",
    "Federal Reserve",
    "Technology Industry",
)

TIMESPAN_OPTIONS: Dict[str, str] = {
    "24 ชั่วโมงล่าสุด": "24h",
    "7 วันล่าสุด": "7d",
    "30 วันล่าสุด": "30d",
    "90 วันล่าสุด": "90d",
    "1 ปีล่าสุด": "1y",
}

_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")


class NewsFetchError(RuntimeError):
    """Raised when GDELT cannot be reached or returns an unexpected payload."""


def _clean_text(value: Optional[str]) -> str:
    if not value:
        return ""
    text = html.unescape(str(value))
    text = _TAG_RE.sub(" ", text)
    return _SPACE_RE.sub(" ", text).strip()


def _parse_seendate(value: Optional[str]) -> Optional[str]:
    """Convert GDELT seendate (YYYYMMDDTHHMMSSZ) to an ISO-like string."""
    if not value:
        return None
    try:
        dt = datetime.strptime(str(value), "%Y%m%dT%H%M%SZ")
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return None


def _dedup_key(article: Dict[str, object]) -> str:
    url = str(article.get("url") or "").strip().lower()
    if url:
        parsed = urlparse(url)
        return f"url:{parsed.netloc}{parsed.path}".rstrip("/")
    title = _clean_text(str(article.get("title") or "")).lower()
    return f"title:{_SPACE_RE.sub('', title)}"


def dedupe_articles(articles: Iterable[Dict[str, object]]) -> List[Dict[str, object]]:
    """Remove repeated stories by canonical URL, then by normalized headline."""
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    unique: List[Dict[str, object]] = []

    for article in articles:
        key = _dedup_key(article)
        title_key = _SPACE_RE.sub("", _clean_text(str(article.get("title") or "")).lower())
        if key in seen_urls or (title_key and title_key in seen_titles):
            continue
        seen_urls.add(key)
        if title_key:
            seen_titles.add(title_key)
        unique.append(article)
    return unique


def fetch_gdelt_news(
    topic: str,
    timespan: str = "7d",
    keyword: str = "",
    max_records: int = 60,
) -> List[Dict[str, object]]:
    """Query one topic from GDELT DOC API and normalize the returned articles."""
    query = f'"{topic}"'
    clean_keyword = _clean_text(keyword)
    if clean_keyword:
        query += f' AND "{clean_keyword}"'
    query += " sourcelang:english"

    params = {
        "query": query,
        "mode": "artlist",
        "format": "json",
        "maxrecords": max(1, min(int(max_records), 250)),
        "sort": "datedesc",
        "timespan": timespan,
    }

    payload = None
    last_error: Exception | None = None
    for attempt, delay in enumerate((0, 1, 3)):
        if delay:
            time.sleep(delay)
        try:
            response = requests.get(
                GDELT_ENDPOINT,
                params=params,
                timeout=REQUEST_TIMEOUT,
                headers={"User-Agent": "NVDA-Dashboard/1.0 (Data Visualization Project)"},
            )
            response.raise_for_status()
            payload = response.json()
            break
        except requests.HTTPError as exc:
            last_error = exc
            status = getattr(exc.response, "status_code", None)
            if status not in (429, 500, 502, 503, 504) or attempt == 2:
                raise NewsFetchError(f"GDELT {topic}: HTTP {status or 'error'}") from exc
        except requests.RequestException as exc:
            last_error = exc
            if attempt == 2:
                raise NewsFetchError(f"GDELT {topic}: {exc}") from exc
        except ValueError as exc:
            raise NewsFetchError(f"GDELT {topic}: ไม่สามารถอ่าน JSON ได้") from exc

    if payload is None:
        raise NewsFetchError(f"GDELT {topic}: {last_error or 'ไม่ตอบสนอง'}")

    raw_articles = payload.get("articles", []) if isinstance(payload, dict) else []
    if isinstance(raw_articles, dict):
        raw_articles = list(raw_articles.values())
    if not isinstance(raw_articles, list):
        raise NewsFetchError(f"GDELT {topic}: รูปแบบข้อมูลไม่ตรงที่คาดหวัง")

    articles: List[Dict[str, object]] = []
    for item in raw_articles:
        if not isinstance(item, dict):
            continue
        title = _clean_text(item.get("title"))
        url = str(item.get("url") or item.get("url_mobile") or "").strip()
        if not title and not url:
            continue
        domain = _clean_text(item.get("domain")) or urlparse(url).netloc
        articles.append(
            {
                "topic": topic,
                "title": title or "(ไม่มีหัวข้อข่าว)",
                "url": url,
                "source": domain or "ไม่ระบุสำนักข่าว",
                "domain": domain or "ไม่ระบุ",
                "country": _clean_text(item.get("sourcecountry")) or "ไม่ระบุ",
                "language": _clean_text(item.get("language")) or "en",
                "published": _parse_seendate(item.get("seendate")),
                "seendate": str(item.get("seendate") or ""),
            }
        )
    return articles


@st.cache_data(ttl=900, show_spinner="กำลังรวบรวมข่าวจาก GDELT...")
def fetch_news_for_topics(
    topics: Tuple[str, ...],
    timespan: str = "7d",
    keyword: str = "",
    max_per_topic: int = 60,
) -> List[Dict[str, object]]:
    """Fetch several topics, merge and de-duplicate them. Cached by argument set."""
    collected: List[Dict[str, object]] = []
    errors: List[str] = []
    for topic in topics:
        try:
            collected.extend(fetch_gdelt_news(topic, timespan, keyword.strip(), max_per_topic))
        except NewsFetchError as exc:
            errors.append(str(exc))
        except Exception as exc:  # defensive: never break the whole page
            errors.append(f"GDELT {topic}: {type(exc).__name__}: {exc}")

    unique = dedupe_articles(collected)
    if not unique and errors:
        raise NewsFetchError(" | ".join(errors[:3]))
    return unique


def clear_news_cache() -> None:
    """No-op placeholder kept for API symmetry; Streamlit cache is cleared centrally."""
    return None


def news_errors_from_last_call() -> Sequence[str]:
    """Return an empty sequence; errors are surfaced by exceptions in this module."""
    return ()
