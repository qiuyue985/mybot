import websocket
import json
import requests
import threading
import time

# ========================
# Telegram配置
# ========================

BOT_TOKEN = "AAE_XEJ94-NPAqCumfrAIVSm1RmgpiA1SLA"
CHAT_ID = "8225209146"

# ========================
# 爆仓阈值
# ========================

SINGLE_ALERT = 100000     # 单次爆仓提醒 (USD)
MINUTE_ALERT = 1000000    # 1分钟爆仓提醒

# ========================
# 爆仓统计
# ========================

long_liq = 0
short_liq = 0
start_time = time.time()

# ========================
# Telegram发送
# ========================

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": CHAT_ID,
        "text": msg
    }
    requests.post(url, data=data)

# ========================
# Websocket处理
# ========================

def on_message(ws, message):
    global long_liq, short_liq

    data = json.loads(message)

    order = data["o"]
    symbol = order["s"]

    if symbol != "BTCUSDT":
        return

    side = order["S"]
    price = float(order["p"])
    qty = float(order["q"])

    amount = price * qty

    if side == "SELL":
        long_liq += amount
        direction = "多单爆仓"
    else:
        short_liq += amount
        direction = "空单爆仓"

    # 单次爆仓提醒
    if amount > SINGLE_ALERT:
        msg = f"""
🚨 BTC大额爆仓

方向: {direction}
金额: ${amount:,.0f}
价格: {price}
"""
        send_telegram(msg)

def on_error(ws, error):
    print("error:", error)

def on_close(ws, close_status_code, close_msg):
    print("connection closed")

def on_open(ws):
    print("connected")

# ========================
# 每分钟统计
# ========================

def minute_checker():
    global long_liq, short_liq, start_time

    while True:
        time.sleep(60)

        total = long_liq + short_liq

        if total > MINUTE_ALERT:

            msg = f"""
🔥 BTC 1分钟爆仓统计

多单爆仓: ${long_liq:,.0f}
空单爆仓: ${short_liq:,.0f}

总爆仓: ${total:,.0f}
"""
            send_telegram(msg)

        long_liq = 0
        short_liq = 0
        start_time = time.time()

# ========================
# 主程序
# ========================

def start_ws():
    ws = websocket.WebSocketApp(
        "wss://fstream.binance.com/ws/!forceOrder@arr",
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    ws.run_forever()

if __name__ == "__main__":

    t = threading.Thread(target=minute_checker)
    t.start()

    start_ws()