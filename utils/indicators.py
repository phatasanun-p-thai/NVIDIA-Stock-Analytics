"""Technical indicators used by the technical-analysis and ML pages."""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """Append trend, momentum and volatility indicators to OHLCV data.

    All calculations use only information available up to and including the
    current row (no forward-looking / shifted future values).
    """
    df = data.copy()
    close = df["Close"]

    # Trend: simple and exponential moving averages.
    df["SMA20"] = close.rolling(window=20, min_periods=20).mean()
    df["SMA50"] = close.rolling(window=50, min_periods=50).mean()
    df["SMA200"] = close.rolling(window=200, min_periods=200).mean()
    df["EMA12"] = close.ewm(span=12, adjust=False, min_periods=12).mean()
    df["EMA26"] = close.ewm(span=26, adjust=False, min_periods=26).mean()

    # RSI(14) with Wilder smoothing (the standard RSI definition).
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    rsi = rsi.where(~(avg_loss.eq(0.0) & avg_gain.gt(0.0)), 100.0)
    rsi = rsi.where(~(avg_loss.eq(0.0) & avg_gain.eq(0.0)), 50.0)
    df["RSI14"] = rsi

    # MACD (12, 26, 9).
    df["MACD"] = df["EMA12"] - df["EMA26"]
    df["MACD_Signal"] = df["MACD"].ewm(span=9, adjust=False, min_periods=9).mean()
    df["MACD_Hist"] = df["MACD"] - df["MACD_Signal"]

    # Return, rolling volatility (annualized) and volume change.
    df["Daily Return"] = close.pct_change()
    df["Rolling Volatility"] = (
        df["Daily Return"].rolling(window=20, min_periods=20).std() * np.sqrt(252.0)
    )
    df["Volume Change"] = df["Volume"].pct_change().replace([np.inf, -np.inf], np.nan)

    # Literal aliases used by the ML feature specification (MA20, MA50, ...).
    df["MA20"] = df["SMA20"]
    df["MA50"] = df["SMA50"]
    df["MA200"] = df["SMA200"]
    df["RSI"] = df["RSI14"]
    df["Volatility"] = df["Rolling Volatility"]

    return df


INDICATOR_DESCRIPTIONS = {
    "SMA20": "ค่าเฉลี่ยราคาปิด 20 วัน ตอบสนองเร็ว แต่สัญญาณปลอมสูง",
    "SMA50": "ค่าเฉลี่ยราคาปิด 50 วัน ใช้ดูแนวโน้มระยะกลาง",
    "SMA200": "ค่าเฉลี่ยราคาปิด 200 วัน ใช้ดูแนวโน้มระยะยาว มีความล่าช้าสูง",
    "EMA12": "ค่าเฉลี่ยแบบถ่วงน้ำหนัก 12 วัน ตอบสนองเร็วกว่า SMA",
    "EMA26": "ค่าเฉลี่ยแบบถ่วงน้ำหนัก 26 วัน ใช้คู่กับ EMA12 ใน MACD",
    "RSI14": "ตัวชี้วัดความแรง 0-100 อ่านค่า >70 และ <30 ด้วยความระมัดระวัง",
    "MACD": "ผลต่าง EMA12 - EMA26 สะท้อนการเปลี่ยนแปลงของโมเมนตัม",
    "MACD_Signal": "ค่าเฉลี่ย MACD 9 วัน ใช้เป็นเส้นอ้างอิงการตัดกัน",
    "Daily Return": "ผลตอบแทนรายวัน (Close_t / Close_t-1 - 1)",
    "Rolling Volatility": "ความผันผวนรายวัน 20 วัน แปลงเป็นรายปีด้วย sqrt(252)",
}

INDICATOR_LIMITATIONS = (
    "Indicator เป็นการสรุปข้อมูลในอดีต ไม่ได้ทำนายอนาคต โดยเฉพาะ SMA200 และ MACD "
    "มีความล่าช้า (lagging) ในตลาดที่ผันผวนสูงควรใช้ร่วมกับปริมาณการซื้อขาวและบริบทข่าว "
    "ตารางและข้อความในหน้านี้เป็นคำอธิบายวิธีอ่านค่า ไม่ใช่คำแนะนำซื้อหรือขาย"
)
