import ccxt
import pandas as pd
import numpy as np
from datetime import datetime
import json
import os
import asyncio
from telegram import Bot

# ===========================================
# AYARLAR — BURAYI DOLDUR
# ===========================================
BOT_TOKEN = "8344324797:AAGmevkNwEzukdzfY2Kco72OC8jWvbv-530"
CHAT_ID = "7163678719"

SYMBOLS = ["BTC/USDT", "ETH/USDT"]
TIMEFRAME = "1h"

# Binance exchange
exchange = ccxt.binance({"enableRateLimit": True})

# logs klasörü yoksa oluştur
if not os.path.exists("logs"):
    os.makedirs("logs")

bot = Bot(token=BOT_TOKEN)

# ======================================================
# OHLC VERİ FONKSİYONU
# ======================================================
def fetch_ohlcv(symbol, timeframe="1h", limit=240):
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = pd.DataFrame(
        ohlcv,
        columns=["timestamp", "open", "high", "low", "close", "volume"]
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    return df


# ======================================================
# ANALİZ FONKSİYONU
# ======================================================
def analyze(df):
    close = df["close"]

    # Hareketli ortalamalar
    ma20 = close.rolling(20).mean().iloc[-1]
    ma50 = close.rolling(50).mean().iloc[-1]
    trend = "Boğa" if ma20 > ma50 else "Ayı"

    # RSI
    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = -delta.where(delta < 0, 0).rolling(14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs.iloc[-1]))

    # Momentum
    momentum = (close.iloc[-1] - close.iloc[-2]) / close.iloc[-2] * 100

    # Mini tahminler
    pred_5 = momentum * 0.5
    pred_15 = momentum * 0.3
    pred_60 = momentum * 0.1

    # Öneri
    if rsi < 30:
        action = "AL"
    elif rsi > 70:
        action = "SAT"
    else:
        action = "BEKLE"

    return {
        "trend": trend,
        "rsi": round(rsi, 2),
        "momentum": round(momentum, 3),
        "pred_5": round(pred_5, 3),
        "pred_15": round(pred_15, 3),
        "pred_60": round(pred_60, 3),
        "action": action
    }


# ======================================================
# MESAJ OLUŞTURMA
# ======================================================
def format_message(symbol, df, a):
    price = df["close"].iloc[-1]

    msg = f"""
💹 *{symbol} Premium Analiz*
Fiyat: *{price} USDT*
Trend: *{a['trend']}*
RSI: *{a['rsi']}*
Momentum: *{a['momentum']} %*

📊 *Tahminler:*
• 5 dk: {a['pred_5']} %
• 15 dk: {a['pred_15']} %
• 1 saat: {a['pred_60']} %

🎯 Öneri: *{a['action']}*

"""
    return msg


# ======================================================
# TELEGRAMA MESAJ GÖNDER (ASYNC)
# ======================================================
async def send_message(text):
    await bot.send_message(chat_id=CHAT_ID, text=text, parse_mode="Markdown")


# ======================================================
# ANA ÇALIŞTIRMA FONKSİYONU
# ======================================================
async def main():
    full_report = ""

    for symbol in SYMBOLS:
        df = fetch_ohlcv(symbol)
        a = analyze(df)
        full_report += format_message(symbol, df, a)

    # Telegram gönder
    await send_message(full_report)

    # log kaydı
    with open(f"logs/{datetime.now().strftime('%Y-%m-%d_%H-%M')}.txt", "w") as f:
        f.write(full_report)


# ======================================================
# ÇALIŞTIR
# ======================================================
if __name__ == "__main__":
    asyncio.run(main())
