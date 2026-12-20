"""Yahoo Finance data access, normalization and quality checks for NVDA."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

TICKER = "NVDA"
COMPANY_NAME = "NVIDIA Corporation"

PERIOD_OPTIONS: Dict[str, str] = {
    "1 เดือน": "1mo",
    "3 เดือน": "3mo",
    "6 เดือน": "6mo",
    "1 ปี": "1y",
    "2 ปี": "2y",
    "5 ปี": "5y",
    "ทั้งหมด": "max",
}

_PERIOD_OFFSETS = {
    "1mo": pd.DateOffset(months=1),
    "3mo": pd.DateOffset(months=3),
    "6mo": pd.DateOffset(months=6),
    "1y": pd.DateOffset(years=1),
    "2y": pd.DateOffset(years=2),
    "5y": pd.DateOffset(years=5),
}


class DataFetchError(RuntimeError):
    """Raised when Yahoo Finance cannot provide usable NVDA data."""


def _to_number(value) -> Optional[float]:
    """Convert API values to a finite float, or None when unavailable."""
    try:
        if value is None or (isinstance(value, float) and np.isnan(value)):
            return None
        number = float(value)
        return number if np.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def _normalize_history(raw: pd.DataFrame) -> pd.DataFrame:
    """Standardize columns, sort chronologically and handle missing/duplicate rows."""
    if raw is None or getattr(raw, "empty", True):
        raise DataFetchError("Yahoo Finance ส่งข้อมูลเปล่าสำหรับ NVDA")

    data = raw.copy()
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(-1)

    if "Date" in data.columns:
        data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
        data = data.dropna(subset=["Date"]).set_index("Date")

    if not isinstance(data.index, pd.DatetimeIndex):
        data.index = pd.to_datetime(data.index, errors="coerce")
    data = data[~data.index.isna()]
    data.index = pd.DatetimeIndex(data.index).tz_localize(None)

    required = ["Open", "High", "Low", "Close", "Volume"]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise DataFetchError(f"ข้อมูลขาดคอลัมน์สำคัญ: {', '.join(missing)}")

    data = data.sort_index()
    before = len(data)
    data = data[~data.index.duplicated(keep="last")]
    duplicates_removed = before - len(data)

    data["Close"] = pd.to_numeric(data["Close"], errors="coerce")
    data = data.dropna(subset=["Close"])
    data = data[data["Close"] > 0]

    for column in ["Open", "High", "Low"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data[["Open", "High", "Low"]] = data[["Open", "High", "Low"]].ffill()
    data[["Open", "High", "Low"]] = data[["Open", "High", "Low"]].fillna(data["Close"])

    data["Volume"] = pd.to_numeric(data["Volume"], errors="coerce").fillna(0).clip(lower=0)
    data = data[required + [c for c in data.columns if c not in required]]

    if len(data) < 2:
        raise DataFetchError("ข้อมูล NVDA มีไม่เพียงพอสำหรับการวิเคราะห์")

    data.attrs["duplicates_removed"] = int(duplicates_removed)
    data.attrs["rows_after_cleanup"] = int(len(data))
    return data


@st.cache_data(ttl=900, show_spinner="กำลังดึงข้อมูลราคา NVDA จาก Yahoo Finance...")
def load_full_history() -> pd.DataFrame:
    """Fetch the full available daily history of NVDA (cached for 15 minutes)."""
    ticker = yf.Ticker(TICKER)
    kwargs = {"period": "max", "interval": "1d", "auto_adjust": False, "actions": False}
    try:
        try:
            # yfinance >= 1.0 removed progress/threads; keep compatibility both ways.
            raw = ticker.history(**kwargs, progress=False, threads=False)
        except TypeError as exc:
            if "unexpected keyword argument" not in str(exc):
                raise
            raw = ticker.history(**kwargs)
    except Exception as exc:  # network / yfinance errors
        raise DataFetchError(f"ไม่สามารถเชื่อมต่อ Yahoo Finance: {exc}") from exc
    return _normalize_history(raw)


def filter_by_period(data: pd.DataFrame, period_key: str) -> pd.DataFrame:
    """Filter an already-loaded history by the selected period label."""
    code = PERIOD_OPTIONS.get(period_key, period_key)
    if code == "max" or code not in _PERIOD_OFFSETS:
        return data.copy()
    end = data.index.max()
    start = end - _PERIOD_OFFSETS[code]
    return data.loc[data.index >= start].copy()


def get_history(period_key: str = "5 ปี") -> pd.DataFrame:
    """Return cleaned price history for the chosen period."""
    return filter_by_period(load_full_history(), period_key)


def get_indicator_data(period_key: str = "5 ปี") -> pd.DataFrame:
    """Compute indicators on full history first, then slice to avoid warm-up NaN."""
    from utils.indicators import add_indicators

    full = add_indicators(load_full_history())
    return filter_by_period(full, period_key)


@st.cache_data(ttl=300, show_spinner="กำลังดึงราคาล่าสุด...")
def fetch_quote() -> Dict[str, Optional[float]]:
    """Fetch live / most recent quote fields from Yahoo Finance."""
    result: Dict[str, Optional[float]] = {
        "price": None,
        "previous_close": None,
        "volume": None,
        "as_of": None,
        "error": None,
    }
    ticker = yf.Ticker(TICKER)
    info: dict = {}
    fast: dict = {}

    try:
        info = ticker.get_info() if hasattr(ticker, "get_info") else ticker.info
        info = info or {}
    except Exception as exc:
        result["error"] = f"info: {exc}"

    try:
        fast = dict(ticker.fast_info or {})
    except Exception as exc:
        result["error"] = f"{result['error'] or ''} fast_info: {exc}".strip()

    result["price"] = _to_number(
        info.get("regularMarketPrice")
        or fast.get("last_price")
        or fast.get("lastPrice")
    )
    result["previous_close"] = _to_number(
        info.get("regularMarketPreviousClose")
        or fast.get("previous_close")
        or fast.get("previousClose")
    )
    result["volume"] = _to_number(
        info.get("regularMarketVolume")
        or fast.get("last_volume")
        or fast.get("day_volume")
    )

    market_time = info.get("regularMarketTime") or fast.get("last_price_timestamp")
    try:
        if market_time is not None and np.isfinite(float(market_time)):
            result["as_of"] = pd.to_datetime(float(market_time), unit="s").strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        result["as_of"] = None

    return result


def get_quote_summary(data: pd.DataFrame) -> Dict[str, object]:
    """Combine the live quote with daily history and derive daily change."""
    quote = fetch_quote()
    last_close = float(data["Close"].iloc[-1])
    prev_close = float(data["Close"].iloc[-2]) if len(data) > 1 else last_close

    price = _to_number(quote.get("price"))
    if price is None:
        price = last_close

    previous_close = _to_number(quote.get("previous_close"))
    if previous_close is None or previous_close <= 0:
        previous_close = prev_close if prev_close > 0 else last_close

    volume = _to_number(quote.get("volume"))
    if volume is None:
        volume = float(data["Volume"].iloc[-1])

    change = price - previous_close
    change_pct = (change / previous_close * 100.0) if previous_close else 0.0

    return {
        "price": price,
        "previous_close": previous_close,
        "last_close": last_close,
        "change": change,
        "change_pct": change_pct,
        "volume": volume,
        "as_of": quote.get("as_of") or data.index[-1].strftime("%Y-%m-%d"),
        "source": "Yahoo Finance quote" if quote.get("price") else "Yahoo Finance daily close",
        "quote_error": quote.get("error"),
    }


def data_quality(data: pd.DataFrame) -> Dict[str, object]:
    """Return a short data-quality report for display in the UI."""
    return {
        "rows": int(len(data)),
        "start": data.index.min().strftime("%Y-%m-%d"),
        "end": data.index.max().strftime("%Y-%m-%d"),
        "duplicates_removed": int(data.attrs.get("duplicates_removed", 0)),
        "missing_close": int(data["Close"].isna().sum()),
        "missing_volume": int(data["Volume"].isna().sum()),
    }


def clear_cache() -> None:
    """Clear all Streamlit caches so Refresh performs real API calls."""
    st.cache_data.clear()


def now_string() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
