"""Machine Learning page: chronological logistic-regression direction classifier."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from utils import model, stock_data, ui


def _confusion_figure(matrix) -> go.Figure:
    labels_x = ["Predicted 0", "Predicted 1"]
    labels_y = ["Actual 0", "Actual 1"]
    fig = go.Figure(
        go.Heatmap(
            z=matrix,
            x=labels_x,
            y=labels_y,
            colorscale=[[0, "#111820"], [0.5, "#14532d"], [1, ui.NVIDIA_GREEN]],
            text=matrix,
            texttemplate="%{text}",
            textfont={"size": 18},
            showscale=False,
        )
    )
    fig.update_layout(xaxis_title="", yaxis_title="")
    return fig


def render() -> None:
    ui.page_header(
        "MACHINE LEARNING",
        "Prediction & Machine Learning",
        "Logistic Regression จำแนกทิศทาง Close วันถัดไป · แบ่ง Train/Test ตามลำดับเวลา",
        ticker="MODEL LAB",
    )

    try:
        history = stock_data.load_full_history()
    except stock_data.DataFetchError as exc:
        st.error(f"ไม่สามารถดึงข้อมูลหุ้นได้: {exc}")
        return

    with st.expander("ตั้งค่าโมเดล", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            test_size = st.slider("สัดส่วนข้อมูลทดสอบ (ช่วงท้าย)", 0.10, 0.40, 0.20, 0.05)
        with c2:
            st.write("Features: Daily Return, MA20, MA50, MA200, RSI, MACD, Volatility, Volume Change")
            st.write("Target: 1 = Close(t+1) > Close(t), 0 = เท่ากับหรือต่ำกว่า")

    try:
        dataset = model.prepare_dataset(history)
        result = model.train_and_evaluate(dataset, test_size)
    except ValueError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        st.error(f"ไม่สามารถฝึกโมเดลได้: {type(exc).__name__}: {exc}")
        return

    metrics = result["metrics"]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Accuracy", f"{metrics['accuracy']:.3f}")
    c2.metric("Precision (Up)", f"{metrics['precision']:.3f}")
    c3.metric("Recall (Up)", f"{metrics['recall']:.3f}")
    c4.metric("F1-score (Up)", f"{metrics['f1']:.3f}")
    c5.metric("ROC-AUC", f"{metrics['roc_auc']:.3f}" if metrics["roc_auc"] is not None else "—")

    st.caption(
        f"Train: {result['train_size']:,} แถว (ถึง {result['train_end']}) · "
        f"Test: {result['test_size']:,} แถว ({result['test_start']} ถึง {result['test_end']}) · "
        f"จำนวนแถวหลังตัด Target ที่ไม่มีข้อมูลวันถัดไป: {len(dataset):,}"
    )

    ui.section_title("Confusion Matrix")
    ui.show_plot(_confusion_figure(result["confusion_matrix"]), height=340, hovermode="closest")

    ui.section_title("Actual vs Predicted (ช่วงทดสอบ)")
    y_test = result["y_test"]
    predicted = np.asarray(result["prediction"])
    display_n = min(120, len(y_test))
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(x=y_test.index[-display_n:], y=y_test.iloc[-display_n:], name="Actual", line={"color": ui.NVIDIA_GREEN, "width": 2})
    )
    fig.add_trace(
        go.Scatter(x=y_test.index[-display_n:], y=predicted[-display_n:], name="Predicted", line={"color": "#f59e0b", "dash": "dot", "width": 1.8})
    )
    fig.update_layout(yaxis_title="Class (0 = Down/Flat, 1 = Up)")
    ui.set_date_range(fig, y_test.index[-display_n:])
    ui.show_plot(fig, height=360)

    ui.section_title("ความน่าจะเป็นของการจำแนก (P(Up))")
    left, right = st.columns([1.3, 1])
    with left:
        hist = go.Figure(go.Histogram(x=result["probability_up"], nbinsx=25, marker_color=ui.NVIDIA_GREEN))
        hist.update_layout(xaxis_title="P(Up)", yaxis_title="จำนวนตัวอย่าง", bargap=0.05)
        ui.show_plot(hist, height=340, hovermode="closest")
    with right:
        try:
            nxt = model.predict_next_direction(dataset, history)
            gauge = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=nxt["probability_up"],
                    number={"suffix": "", "valueformat": ".3f"},
                    title={"text": f"P(Up) สำหรับวันถัดไป<br>ข้อมูลถึง {nxt['as_of']}"},
                    gauge={
                        "axis": {"range": [0, 1]},
                        "bar": {"color": ui.NVIDIA_GREEN},
                        "steps": [
                            {"range": [0, 0.5], "color": "#3f1d24"},
                            {"range": [0.5, 1], "color": "#16351f"},
                        ],
                    },
                )
            )
            ui.show_plot(gauge, height=340, hovermode="closest")
            st.caption(f"Class ที่โมเดลเลือก: {nxt['predicted_class']} (1 = Up, 0 = Down/Flat)")
        except ValueError as exc:
            st.warning(str(exc))

    with st.expander("น้ำหนัก Features (StandardScaler + Logistic Regression)"):
        ui.dataframe(model.coefficient_table(result["pipeline"]).round(4), hide_index=True)
        st.caption("Coefficient อยู่ในหน่วยของ feature ที่ถูก scale แล้ว ห้ามตีความเป็นเปอร์เซ็นต์ของราคา")

    ui.section_title("ข้อจำกัดและการป้องกันข้อมูลอนาคต")
    ui.note(
        "Features ทุกตัวใช้ข้อมูล ณ วันที่ t เท่านั้น ผลตอบแทนรายวันเทียบกับวันก่อนหน้า "
        "ค่า Target ของแถวสุดท้ายถูกตั้งเป็น NaN และตัดออกเพราะไม่มี Close(t+1) "
        "การแบ่งข้อมูลใช้ลำดับเวลา ( trains ก่อน test หลัง ) ไม่มีการสุ่ม จึงไม่มีการรั่วของข้อมูลในอนาคต "
        "StandardScaler ถูกใส่ใน Pipeline เพื่อให้ fit เฉพาะข้อมูล Train ตอนประเมินผล"
    )
    st.warning(model.MODEL_DISCLAIMER)
    st.caption(
        "Accuracy เพียงอย่างเดียวอาจหลอกในข้อมูลที่คลาสไม่สมดุล "
        "ควรดู Precision/Recall/F1 ร่วมกับ Confusion Matrix และบริบทข่าวเสมอ"
    )
