import time
from datetime import datetime
import numpy as np
import pandas as pd
import requests
import yfinance as yf

TELEGRAM_TOKEN = "8837238678:AAG2QKkJi_0jgj4aXby0LP0xBFfo7CDiXyg"
TELEGRAM_CHAT_ID = "6148458763"

last_processed_candle = None


def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
    }
    try:
        response = requests.post(url, json=payload)
        return response.status_code == 200
    except Exception as e:
        print(f"⚠️ Error: {e}")
        return False


def run_strategy(symbol="BTC-USD", account_balance=10000, risk_pct=1.0):
    global last_processed_candle

    df = yf.download(symbol, period="5d", interval="15m", progress=False)
    if df.empty:
        return

    df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
    df["EMA_200"] = df["Close"].ewm(span=200, adjust=False).mean()

    high_low = df["High"] - df["Low"]
    high_pc = np.abs(df["High"] - df["Close"].shift(1))
    low_pc = np.abs(df["Low"] - df["Close"].shift(1))
    tr = pd.concat([high_low, high_pc, low_pc], axis=1).max(axis=1)
    df["ATR"] = tr.rolling(window=14).mean()

    latest_candle_time = df.index[-1].strftime("%Y-%m-%d %H:%M:%S")

    if latest_candle_time == last_processed_candle:
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Waiting for new candle..."
        )
        return

    close_price = float(df["Close"].iloc[-1])
    ema50 = float(df["EMA_50"].iloc[-1])
    ema200 = float(df["EMA_200"].iloc[-1])
    atr_val = float(df["ATR"].iloc[-1])

    max_risk = account_balance * (risk_pct / 100.0)
    signal_type = None

    if close_price > ema50 and close_price > ema200:
        signal_type = "BUY"
        sl = close_price - (atr_val * 1.5)
        tp = close_price + (atr_val * 3.0)
        units = max_risk / (close_price - sl)
    elif close_price < ema50 and close_price < ema200:
        signal_type = "SELL"
        sl = close_price + (atr_val * 1.5)
        tp = close_price - (atr_val * 3.0)
        units = max_risk / (sl - close_price)

    if signal_type:
        icon = "🟢" if signal_type == "BUY" else "🔴"
        msg = f"""
{icon} <b>تنبيه تداول آلي جديد ({signal_type})</b> {icon}
----------------------------------
<b>الرمز:</b> {symbol}
<b>سعر الدخول:</b> ${close_price:,.2f}
<b>توقيت الشمعة:</b> {latest_candle_time}

🎯 <b>إدارة المخاطر والأهداف (ATR):</b>
• <b>إيقاف الخسارة (SL):</b> ${sl:,.2f}
• <b>جني الأرباح (TP):</b> ${tp:,.2f}
• <b>حجم الصفقة:</b> {units:.4f} وحدة
• <b>المخاطرة المسموحة:</b> ${max_risk:,.2f} ({risk_pct}%)
        """
        if send_telegram_alert(msg):
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Alert Sent!")
            last_processed_candle = latest_candle_time


if __name__ == "__main__":
    send_telegram_alert(
        "🚀 <b>تم تشغيل نظام التداول الآلي من السحاب بنجاح!</b>"
    )
    while True:
        try:
            run_strategy(symbol="BTC-USD")
            time.sleep(900)
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(60)
