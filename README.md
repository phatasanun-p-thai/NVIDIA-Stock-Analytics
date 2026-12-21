# NVDA Insight – Financial Intelligence Dashboard

Dashboard วิเคราะห์หุ้น NVIDIA (NASDAQ: NVDA) ด้วย Streamlit และ Python ใช้ **ข้อมูลจริงจาก Yahoo Finance** และ **ข่าวจริงจาก GDELT DOC 2.0 API** ไม่มีการสร้างข้อมูลจำลองเพื่อแสดงผลวิเคราะห์

UI แบบ Dark Premium ใช้ NVIDIA Green เป็นสีหลัก มี Sidebar แบบกลุ่มเมนู พร้อม KPI Cards, Market Trend และ Latest News Preview ในหน้า Overview

เหมาะสำหรับนำเสนอรายวิชา Data Visualization เพราะแสดงที่มาข้อมูล วิธีคำนวณ ผลลัพธ์ และข้อจำกัดของแต่ละการวิเคราะห์อย่างชัดเจน

---

## 1. ฟีเจอร์หลัก

| หน้า | รายละเอียด |
|---|---|
| Overview | Latest Price, Daily Change, Trading Volume, 52-Week High/Low, RSI14, Price + SMA20/50/200, Volume, Market Trend, Latest News Preview |
| Stock Price Analysis | เปลี่ยนรูปแบบกราฟได้ 4 แบบ (Candlestick / Line / Bar / Scatter) พร้อม SMA toggle, Volume subplot, Zoom/Pan/Hover, เลือกช่วงเวลาและวันที่ |
| Technical Analysis | SMA20/50/200, EMA12/26, RSI14, MACD/Signal/Hist, Daily Return, Rolling Volatility พร้อมคำอธิบายและข้อจำกัด |
| Global News Intelligence | GDELT DOC API, 10 หัวข้อข่าว, Keyword, ช่วงเวลา, de-duplication, link ต้นฉบับ ประเทศและสำนักข่าว |
| Sentiment Analysis | VADER (headline ภาษาอังกฤษ), Pie/Bar/Timeline, ตารางคะแนน, ตัดข่าวที่ไม่ได้คะแนนออกจากสัดส่วน |
| Prediction & ML | Logistic Regression + StandardScaler ใน Pipeline, แบ่ง Train/Test ตามลำดับเวลา, Accuracy/Precision/Recall/F1, Confusion Matrix, Probability |

---

## 2. ที่มาข้อมูลและข้อจำกัด

- **ราคาหุ้น:** Yahoo Finance (`yfinance`) ผ่าน `yf.Ticker("NVDA").history(period="max", interval="1d")`
- **Quote/live price:** `ticker.info` / `ticker.fast_info` หากไม่ได้จะใช้ราคาปิดรายวันและแจ้งในหน้า Overview
- **ข่าว:** GDELT DOC 2.0 API `https://api.gdeltproject.org/api/v2/doc/doc` mode `artlist` ไม่ต้องใช้ API Key
- **Sentiment:** `vaderSentiment` วิเคราะห์ **headline ภาษาอังกฤษเท่านั้น** ไม่ใช่เนื้อหาข่าวทั้งหมด และไม่รองรับภาษาไทยโดยตรง
- **ข้อควรระวัง:**Indicator และโมเดล Machine Learning ใช้ข้อมูลในอดีต ไม่ใช่การรับประกันราคาในอนาคต และไม่ใช่คำแนะนำการลงทุน

Dashboard ไม่ได้เก็บ API Key ไว้ในโค้ด หากต้องการขยายเป็น News API อื่น ให้ใช้ Streamlit Secrets (`st.secrets`) หรือ Environment Variables เท่านั้น

---

## 3. ติดตั้งบน Windows

### 3.1 ตรวจสอบ Python

เปิด **PowerShell** แล้วรัน:

```powershell
python --version
```

แนะนำ Python 3.10 ขึ้นไป หากไม่มีให้ดาวน์โหลดจาก python.org และระหว่างติดตั้งให้ติ๊ก **Add Python to PATH**

### 3.2 สร้าง Virtual Environment

ใน PowerShell ที่ตำแหน่งที่ต้องการเก็บโปรเจกต์:

```powershell
cd C:\
python -m venv nvda-env
.\nvda-env\Scripts\Activate.ps1
```

หากพบ error เรื่อง Execution Policy ให้รันคำสั่งนี้ก่อน แล้ว activate ใหม่:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 3.3 ติดตั้ง Dependencies

```powershell
cd C:\nvidia_stock_dashboard
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 4. เปิดใช้งาน Dashboard

```powershell
cd C:\nvidia_stock_dashboard
streamlit run app.py
```

Streamlit จะเปิด URL `http://localhost:8501` ในเบราว์เซอร์โดยอัตโนมัติ

เปิดหน้าเฉพาะได้โดยตรง เช่น:

```powershell
streamlit run pages\3_Technical_Analysis.py
```

กด **Refresh ข้อมูล** ที่ Sidebar เพื่อล้าง Cache และดึงข้อมูลใหม่จาก Yahoo Finance/GDELT

---

## 5. โครงสร้างไฟล์

```text
nvidia_stock_dashboard/
├── app.py                          # ตัวเริ่มต้นหลัก + navigation
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml                 # Dark theme ของ Streamlit
├── assets/
│   ├── logo.png
│   └── styles.css                  # Premium dark theme CSS
├── pages/
│   ├── 1_Overview.py
│   ├── 2_Stock_Analysis.py
│   ├── 3_Technical_Analysis.py
│   ├── 4_Global_News.py
│   ├── 5_Sentiment_Analysis.py
│   └── 6_Prediction.py
├── utils/
│   ├── stock_data.py               # yfinance, cache, cleanup, quote
│   ├── indicators.py               # SMA/EMA/RSI/MACD/Return/Volatility
│   ├── news_api.py                 # GDELT + dedup
│   ├── sentiment.py                # VADER wrapper
│   ├── model.py                    # Pipeline, chronological split, metrics
│   └── ui.py                       # Dark theme, KPI cards, navigation
└── views/
    ├── overview.py
    ├── stock_analysis.py
    ├── technical_analysis.py
    ├── global_news.py
    ├── sentiment_analysis.py
    ├── prediction.py
    └── news_common.py
```

ไฟล์ใน `pages/` เป็น entry point ของแต่ละหน้า ส่วน logic อยู่ใน `views/` และ `utils/` เพื่อให้ทดสอบและนำกลับใช้ได้ง่าย

---

## 6. วิธีการวิเคราะห์ที่ใช้

### 6.1 การจัดการข้อมูลราคา

- ดึงประวัติรายวันทั้งหมด แล้วค่อยตัดตามช่วงเวลาที่เลือก
- คำนวณ Indicator จากประวัติทั้งหมดก่อนตัดช่วง เพื่อไม่ให้ SMA200 เป็น NaN ในช่วงสั้น
- ลบ duplicate ตามวันที่ (keep last), เรียงลำดับเวลา, จัดการ missing OHLC ด้วย ffill และใช้ Close เป็น fallback
- ใช้ `@st.cache_data` TTL 15 นาทีสำหรับราคา และ 5 นาทีสำหรับ quote

### 6.2 การป้องกัน Data Leakage ในโมเดล

- Features ของวัน `t` ใช้ Close/Owner/Volume ของวัน `t` และวันก่อนหน้าเท่านั้น
- Target คือ `(Close(t+1) > Close(t))` และแถวสุดท้ายที่ไม่มี `t+1` ถูกตั้งเป็น NaN แล้วตัดออก
- แบ่งข้อมูลแบบ **Train ก่อน Test หลัง** ตามลำดับเวลา ไม่ใช้การสุ่มข้อมูล
- `StandardScaler` อยู่ใน `Pipeline` จึง fit เฉพาะชุด Train ตอนประเมินผล

### 6.3 Sentiment

- ใช้ threshold มาตรฐานของ VADER: compound ≥ 0.05 = Positive, ≤ −0.05 = Negative, นั่นคือ Neutral
- ข่าวที่ score ไม่ได้จะถูกตัดออกทั้งจำนวน และไม่นำมารวมใน Pie/Bar

---

## 7. แก้ปัญหาที่พบบ่อย

| อาการ | แนวทาง |
|---|---|
| `No module named vaderSentiment` | `pip install vaderSentiment` แล้ว restart Streamlit |
| หน้า Overview ขึ้น "API ไม่พร้อมใช้งาน" | ตรวจอินเทอร์เน็ต/ firewalls แล้วกด Refresh ข้อมูล |
| GDELT ไม่ตอบสนอง | GDELT บางครั้ง rate-limit รอ 1–2 นาทีแล้วลองใหม่ หรือลดจำนวนหัวข้อ |
| SMA200 เป็น NaN | เลือกช่วงเวลา 1 ปีขึ้นไปใน Sidebar |
| หน้าเว็บไม่เปลี่ยนตาม Sidebar | ให้ใช้ radio ใน Sidebar ของ Dashboard หรือเปิดไฟล์ใน `pages/` โดยตรง |

---

## 8. ข้อจำกัดโดยรวม

- Yahoo Finance และ GDELT เป็นบริการภายนอก อาจไม่พร้อมใช้งานชั่วคราว
- ราคา "ล่าสุด" อาจเป็นราคาระหว่างวันและยังไม่ใช่ราคาปิดทางการ
- GDELT `seendate` คือเวลาที่ระบบพบข่าว ไม่ได้ตรงกับเวลาเผยแพร่ต้นฉบับเสมอไป
- VADER วิเคราะห์โทนภาษาไม่ได้วิเคราะห์บริบทการเงินเชิงลึก
- โมเดล Logistic Regression เป็นการทดลองจำแนก ไม่ใช่การทำนายราคาที่เชื่อถือได้สำหรับการลงทุน
