"""VADER sentiment scoring for English news headlines from GDELT."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import streamlit as st

POSITIVE_THRESHOLD = 0.05
NEGATIVE_THRESHOLD = -0.05

MODEL_NOTE = (
    "ใช้ VADER กับ headline ภาษาอังกฤษเท่านั้น ไม่ใช่การวิเคราะห์เนื้อหาข่าวทั้งหมด "
    "และไม่ได้อ่านบทความต้นฉบับ VADER ถูกออกแบบสำหรับภาษาอังกฤษ จึงไม่รองรับภาษาไทยโดยตรง "
    "คะแนน compound อยู่ในช่วง -1 ถึง 1 และสะท้อนน้ำหนักคำ ไม่ได้สะท้อนความสำคัญของข่าวต่อราคาหุ้น"
)

_analyzer = None


class SentimentDependencyError(RuntimeError):
    """Raised when the optional VADER package is not installed."""


def _get_analyzer():
    global _analyzer
    if _analyzer is None:
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        except ImportError as exc:
            raise SentimentDependencyError(
                "ไม่พบแพ็กเกจ vaderSentiment กรุณาติดตั้งด้วยคำสั่ง: pip install vaderSentiment"
            ) from exc
        _analyzer = SentimentIntensityAnalyzer()
    return _analyzer


def label_from_compound(compound: float) -> str:
    if compound >= POSITIVE_THRESHOLD:
        return "Positive"
    if compound <= NEGATIVE_THRESHOLD:
        return "Negative"
    return "Neutral"


@st.cache_data(ttl=3600, show_spinner=False)
def score_text(text: str) -> Optional[float]:
    """Return VADER compound score for a non-empty English headline."""
    if not text or not str(text).strip():
        return None
    scores = _get_analyzer().polarity_scores(str(text))
    compound = scores.get("compound")
    try:
        value = float(compound)
    except (TypeError, ValueError):
        return None
    return value if -1.0 <= value <= 1.0 else None


def annotate_articles(
    articles: List[Dict[str, object]],
) -> Tuple[List[Dict[str, object]], int]:
    """Attach sentiment labels, discarding any article that cannot be scored."""
    scored: List[Dict[str, object]] = []
    skipped = 0
    for article in articles:
        compound = score_text(str(article.get("title") or ""))
        if compound is None:
            skipped += 1
            continue
        item = dict(article)
        item["compound"] = compound
        item["sentiment"] = label_from_compound(compound)
        scored.append(item)
    return scored, skipped


def summarize(scored: List[Dict[str, object]]) -> Dict[str, object]:
    """Compute counts and average score from scored articles only."""
    counts = {"Positive": 0, "Neutral": 0, "Negative": 0}
    total = 0.0
    for article in scored:
        label = str(article.get("sentiment"))
        if label in counts:
            counts[label] += 1
        value = article.get("compound")
        if isinstance(value, (int, float)):
            total += float(value)
    n = len(scored)
    return {
        "counts": counts,
        "total": n,
        "average": (total / n) if n else 0.0,
        "dominant": max(counts, key=counts.get) if n else "ไม่มีข้อมูล",
    }
