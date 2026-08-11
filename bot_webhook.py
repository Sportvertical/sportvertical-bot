import os
import requests
import logging
from flask import Flask, request, jsonify
from datetime import datetime, time as dt_time

app = Flask(__name__)

# --- Читаем переменные окружения ---
TOKEN = os.environ.get("TOKEN")
if not TOKEN:
    raise ValueError("❌ Переменная TOKEN не задана!")

WORK_START_STR = os.environ.get("WORK_START", "7:00")
WORK_END_STR = os.environ.get("WORK_END", "10:00")
WORK_START = dt_time(*map(int, WORK_START_STR.split(':')))
WORK_END = dt_time(*map(int, WORK_END_STR.split(':')))

AUTO_REPLY_TEXT = os.environ.get("AUTO_REPLY_TEXT",
    "Здравствуйте! К сожалению, сейчас мы не работаем. "
    "Мы свяжемся с вами завтра в рабочее время (с 10:00 до ...). "
    "Спасибо за понимание!"
)

BASE_URL = "https://platform-api2.max.ru"
WORK_DAYS = [0, 1, 2, 3, 4, 5, 6]  # все дни

logging.basicConfig(level=logging.INFO)
# --------------------------------------------

def is_working_time():
    now = datetime.now()
    if now.weekday() not in WORK_DAYS:
        return False
    if WORK_START <= WORK_END:
        return WORK_START <= now.time() <= WORK_END
    else:
        return now.time() >= WORK_START or now.time() <= WORK_END

def send_message(user_id, text):
    url = f"{BASE_URL}/messages?user_id={user_id}"
    headers = {
        "Authorization": TOKEN,
        "Content-Type": "application/json"
    }
    payload = {"text": text}
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10, verify=False)
        resp.raise_for_status()
        logging.info(f"✅ Сообщение отправлено пользователю {user_id}")
        return resp.json()
    except Exception as e:
        logging.error(f"❌ Ошибка отправки: {e}")
        return None

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    logging.info(f"🔔 Получено событие: {data}")

    if data and data.get('update_type') == 'message_created':
        user_id = data.get('user_id')
        text = data.get('text') or data.get('message', {}).get('text', '')
        logging.info(f"📩 Сообщение от {user_id}: {text}")

        if user_id and not is_working_time():
            send_message(user_id, AUTO_REPLY_TEXT)
        else:
            logging.info("⏳ Рабочее время или нет user_id — автоответ не отправлен")

    return jsonify({"status": "ok"}), 200

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 8000))
    logging.info(f"🚀 Бот запущен на порту {port} и ждёт Webhook...")
    app.run(host='0.0.0.0', port=port)
