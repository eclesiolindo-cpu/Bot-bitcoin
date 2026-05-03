import os
import asyncio
import logging
import requests
from datetime import datetime
import pandas as pd
import pandas_ta as ta
import ccxt
from telegram import Bot
from telegram.constants import ParseMode
import schedule

# ========================= CONFIG =========================
TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
CHART_API_KEY = os.getenv("CHART_IMG_API_KEY")

bot = Bot(token=TOKEN)
exchange = ccxt.binance()

logging.basicConfig(level=logging.INFO)

# ===================== FUNÇÕES =====================

async def send_message(text: str, image_url: str = None):
    """Envia mensagem com ou sem imagem"""
    try:
        if image_url:
            await bot.send_photo(
                chat_id=CHAT_ID,
                photo=image_url,
                caption=text,
                parse_mode=ParseMode.HTML
            )
        else:
            await bot.send_message(
                chat_id=CHAT_ID,
                text=text,
                parse_mode=ParseMode.HTML
            )
    except Exception as e:
        print(f"Erro ao enviar mensagem: {e}")

def get_tradingview_chart():
    """Gera gráfico real do TradingView"""
    url = "https://api.chart-img.com/v2/tradingview/advanced-chart"
    payload = {
        "symbol": "BINANCE:BTCUSDT",
        "interval": "60",
        "theme": "dark",
        "width": 1280,
        "height": 720,
        "studies": ["RSI", "MACD", "BB", "EMA"],
        "show_volume": True
    }
    headers = {
        "x-api-key": CHART_API_KEY,
        "Content-Type": "application/json"
    }
    
    try:
        r = requests.post(url, json=payload, headers=headers, timeout=30)
        if r.status_code == 200:
            return r.json().get("image_url")
    except Exception as e:
        print(f"Erro Chart-IMG: {e}")
    return None

def analyze_btc():
    """Análise técnica"""
    try:
        bars = exchange.fetch_ohlcv('BTC/USDT', timeframe='1h', limit=200)
        df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # Indicadores
        df['rsi'] = ta.rsi(df['close'], length=14)
        df['ema20'] = ta.ema(df['close'], length=20)
        df['ema50'] = ta.ema(df['close'], length=50)
        macd = ta.macd(df['close'])
        df = pd.concat([df, macd], axis=1)
        
        current = df.iloc[-1]
        
        signal = "NEUTRAL"
        if current['rsi'] < 38 and current['ema20'] > current['ema50']:
            signal = "STRONG_BUY"
        elif current['rsi'] > 68 and current['ema20'] < current['ema50']:
            signal = "STRONG_SELL"
        elif current['close'] > current['ema20'] > current['ema50']:
            signal = "BUY"
        elif current['close'] < current['ema20'] < current['ema50']:
            signal = "SELL"
        
        return {
            "signal": signal,
            "price": round(current['close'], 2),
            "rsi": round(current['rsi'], 1)
        }
    except Exception as e:
        print(f"Erro na análise: {e}")
        return None

# ===================== SINais =====================

async def send_signal():
    analysis = analyze_btc()
    if not analysis or analysis["signal"] == "NEUTRAL":
        return

    chart_url = get_tradingview_chart()

    if "BUY" in analysis["signal"]:
        entry = analysis["price"]
        sl = round(entry * 0.962, 2)
        tp1 = round(entry * 1.04, 2)
        tp2 = round(entry * 1.085, 2)

        text = f"""<b>🚀 SINAL PREMIUM BTC/USDT</b>

📈 <b>DIREÇÃO:</b> <b>BUY</b>
💰 <b>Entrada:</b> ${entry}
🛑 <b>Stop Loss:</b> ${sl}
🎯 <b>TP1:</b> ${tp1} (+4%)
🎯 <b>TP2:</b> ${tp2} (+8.5%)

RSI: {analysis['rsi']} | Tendência: Alcista

<i>"Oportunidades como esta são para quem tem disciplina. Execute com confiança."</i> 💎"""
        
    else:
        entry = analysis["price"]
        sl = round(entry * 1.038, 2)
        tp1 = round(entry * 0.96, 2)

        text = f"""<b>🔻 SINAL DE SAÍDA / SHORT - BTC/USDT</b>

📉 <b>DIREÇÃO:</b> <b>SELL</b>
💰 <b>Entrada:</b> ${entry}
🛑 <b>Stop Loss:</b> ${sl}
🎯 <b>TP1:</b> ${tp1}

<i>"Proteja seu capital. O mercado recompensa a cautela."</i> 🛡️"""

    await send_message(text, chart_url)

async def send_market_news():
    text = f"""<b>📊 MARKET UPDATE • {datetime.now().strftime('%H:%M')}</b>

Bitcoin continua em movimento. Fique atento aos níveis principais.

• Disciplina acima de tudo
• Gestão de risco é sagrada
• Paciência gera lucros consistentes

Mantenha o foco. Estamos construindo algo grande. 🔥"""
    await send_message(text)

async def send_online_confirmation():
    text = """<b>✅ BOT PREMIUM ATIVADO COM SUCESSO</b>

Sistema de análise técnica + Gráficos reais do TradingView + Sinais completos (SL + TP) iniciado.

Pronto para operar com excelência.

<b>Disciplina. Paciência. Resultados.</b> 💎"""
    await send_message(text)

# ===================== MAIN =====================

async def main():
    await send_online_confirmation()
    
    # Agendamentos
    schedule.every(4).hours.do(lambda: asyncio.create_task(send_signal()))
    schedule.every(2).hours.do(lambda: asyncio.create_task(send_market_news()))
    
    # Primeira execução
    await asyncio.sleep(8)
    await send_signal()
    
    while True:
        schedule.run_pending()
        await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(main())