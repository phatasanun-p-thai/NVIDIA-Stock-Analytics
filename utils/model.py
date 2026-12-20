"""Chronological logistic-regression classification of next-day NVDA direction."""

from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from utils.indicators import add_indicators

FEATURE_COLUMNS = [
    "Daily Return",
    "MA20",
    "MA50",
    "MA200",
    "RSI",
    "MACD",
    "Volatility",
    "Volume Change",
]
TARGET_COLUMN = "Target"

MODEL_DISCLAIMER = (
    "นี่เป็นการทดลองจำแนกทิศทางราคาในวันซื้อขายถัดไปเท่านั้น "
    "ไม่ใช่การรับประกันราคาหุ้นในอนาคต และไม่ใช่คำแนะนำการลงทุน"
)


def prepare_dataset(data: pd.DataFrame) -> pd.DataFrame:
    """Build features from day t and a target from close(t+1) > close(t).

    The final row has no observable next-day close, so its target is set to NaN
    and removed. No future value is ever used as an input feature.
    """
    df = add_indicators(data).copy()

    next_close = df["Close"].shift(-1)
    df[TARGET_COLUMN] = np.where(next_close > df["Close"], 1, 0)
    # Explicitly drop the unknown target of the last observation.
    df.iloc[-1, df.columns.get_loc(TARGET_COLUMN)] = np.nan

    columns = FEATURE_COLUMNS + [TARGET_COLUMN]
    model_df = df.dropna(subset=columns).copy()
    model_df[TARGET_COLUMN] = model_df[TARGET_COLUMN].astype(int)
    return model_df


def make_pipeline() -> Pipeline:
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "classifier",
                LogisticRegression(
                    max_iter=2000,
                    class_weight="balanced",
                    random_state=42,
                    solver="lbfgs",
                ),
            ),
        ]
    )


def chronological_split(length: int, test_size: float) -> int:
    """Return a split index that keeps the time order (train first, test last)."""
    if not 0.05 <= test_size <= 0.5:
        raise ValueError("test_size ต้องอยู่ระหว่าง 0.05 ถึง 0.50")
    split = int(length * (1.0 - test_size))
    return max(30, min(split, length - 10))


def train_and_evaluate(
    model_df: pd.DataFrame, test_size: float = 0.2
) -> Dict[str, object]:
    """Train on earlier rows, evaluate on the most recent held-out rows."""
    if len(model_df) < 60:
        raise ValueError("ต้องการข้อมูลอย่างน้อย 60 แถวหลังจัดการ Missing Values")

    X = model_df[FEATURE_COLUMNS]
    y = model_df[TARGET_COLUMN].astype(int)
    split = chronological_split(len(model_df), test_size)
    X_train, X_test = X.iloc[:split], X.iloc[split:]
    y_train, y_test = y.iloc[:split], y.iloc[split:]

    pipeline = make_pipeline()
    pipeline.fit(X_train, y_train)
    prediction = pipeline.predict(X_test)
    probability_up = (
        pipeline.predict_proba(X_test)[:, 1]
        if hasattr(pipeline, "predict_proba")
        else np.full(len(y_test), np.nan)
    )

    try:
        roc = float(roc_auc_score(y_test, probability_up)) if len(y_test.unique()) > 1 else None
    except ValueError:
        roc = None

    metrics = {
        "accuracy": float(accuracy_score(y_test, prediction)),
        "precision": float(precision_score(y_test, prediction, zero_division=0)),
        "recall": float(recall_score(y_test, prediction, zero_division=0)),
        "f1": float(f1_score(y_test, prediction, zero_division=0)),
        "roc_auc": roc,
    }

    return {
        "pipeline": pipeline,
        "X_test": X_test,
        "y_test": y_test,
        "prediction": prediction,
        "probability_up": probability_up,
        "metrics": metrics,
        "confusion_matrix": confusion_matrix(y_test, prediction, labels=[0, 1]),
        "split_index": split,
        "train_size": len(X_train),
        "test_size": len(X_test),
        "train_end": str(X_train.index[-1].date()),
        "test_start": str(X_test.index[0].date()),
        "test_end": str(X_test.index[-1].date()),
    }


def probability_by_class(prob: float) -> Dict[str, float]:
    return {"Down/Flat": 1.0 - float(prob), "Up": float(prob)}


def predict_next_direction(
    model_df: pd.DataFrame, history: pd.DataFrame | None = None
) -> Dict[str, object]:
    """Refit on all labeled rows and classify the next trading day.

    The target-less final row is excluded from training but its features are
    still known, so they are used here to predict the following session.
    """
    if len(model_df) < 60:
        raise ValueError("ข้อมูลไม่เพียงพอสำหรับทำนายวันซื้อขายถัดไป")

    pipeline = make_pipeline()
    pipeline.fit(model_df[FEATURE_COLUMNS], model_df[TARGET_COLUMN].astype(int))

    feature_source = add_indicators(history) if history is not None else model_df
    labeled_free = feature_source.dropna(subset=FEATURE_COLUMNS)
    if labeled_free.empty:
        raise ValueError("ไม่มี Feature ที่ใช้ได้ในแถวล่าสุด")
    latest = labeled_free[FEATURE_COLUMNS].tail(1)

    probability = float(pipeline.predict_proba(latest)[0, 1])
    predicted = int(probability >= 0.5)
    return {
        "probability_up": probability,
        "predicted_class": predicted,
        "as_of": str(labeled_free.index[-1].date()),
    }


def coefficient_table(pipeline: Pipeline) -> pd.DataFrame:
    """Show scaled logistic-regression coefficients for feature interpretation."""
    classifier = pipeline.named_steps["classifier"]
    coefficients = np.asarray(classifier.coef_).ravel()
    return (
        pd.DataFrame({"Feature": FEATURE_COLUMNS, "Coefficient": coefficients})
        .assign(Absolute=lambda d: d["Coefficient"].abs())
        .sort_values("Absolute", ascending=False)
        .drop(columns="Absolute")
        .reset_index(drop=True)
    )
