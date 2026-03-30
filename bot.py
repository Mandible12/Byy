import telebot
from telebot import types
import os
import re
import phonenumbers
import io
from flask import Flask, request

# 1. Инициализация
TOKEN = os.environ.get("BOT_TOKEN")
# URL твоего спейса (обязательно с https://)
APP_URL = os.environ.get("APP_URL") 

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# --------- Твои функции обработки (без изменений) ---------

def normalize_phone(phone):
    phone = re.sub(r"\D", "", phone)
    if not phone: return None
    if phone.startswith("0") and len(phone) == 10:
        phone = "38" + phone
    try:
        if not phone.startswith("+"): phone = "+" + phone
        parsed = phonenumbers.parse(phone)
        if phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except: pass
    return None

def classify_lines(lines):
    EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    TG_REGEX = r'(?:@|t\.me\/|https:\/\/t\.me\/)([a-zA-Z0-9_]{5,32})'
    phones, telegrams, emails, other = set(), set(), set(), set()
    for line in lines:
        line = line.strip()
        if not line: continue
        if re.fullmatch(EMAIL_REGEX, line.lower()):
            emails.add(line.lower())
            continue
        tg_match = re.search(TG_REGEX, line)
        if tg_match:
            telegrams.add(f"@{tg_match.group(1).lower()}")
            continue
        phone = normalize_phone(line)
        if phone:
            phones.add(phone)
            continue
        other.add(line)
    return phones, telegrams, emails, other

def create_in_memory_file(data):
    stream = io.BytesIO()
    content = "\n".join(sorted(list(data)))
    stream.write(content.encode('utf-8'))
    stream.seek(0)
    return stream

def process_and_send(chat_id, text):
    raw_lines = text.splitlines()
    phones, telegrams, emails, other = classify_lines(raw_lines)
    stats = (
        f"📊 **Статистика**\n\n"
        f"✅ Уникальных контактов: {len(phones) + len(telegrams) + len(emails)}\n"
        f"📱 Телефоны: {len(phones)}\n"
        f"👤 Telegram: {len(telegrams)}\n"
        f"📧 Email: {len(emails)}\n"
        f"📦 Остальное: {len(other)}"
    )
    bot.send_message(chat_id, stats, parse_mode="Markdown")
    files_to_send = {"phones.txt": phones, "telegrams.txt": telegrams, "emails.txt": emails, "other.txt": other}
    for filename, data in files_to_send.items():
        if data:
            file_stream = create_in_memory_file(data)
            file_stream.name = filename
            bot.send_document(chat_id, file_stream)

# --------- Хэндлеры ---------

@bot.message_handler(commands=["start"])
def start(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("ℹ️ Помощь")
    bot.send_message(message.chat.id, "👋 Бот работает через Webhooks! Пришли список контактов.", reply_markup=kb)

@bot.message_handler(content_types=["text"])
def handle_text(message):
    if message.text == "ℹ️ Помощь":
        bot.send_message(message.chat.id, "Отправь список текстом или файлом.")
        return
    process_and_send(message.chat.id, message.text)

@bot.message_handler(content_types=["document"])
def handle_file(message):
    if not message.document.file_name.endswith(".txt"):
        bot.reply_to(message, "⚠️ Нужен .txt файл")
        return
    file_info = bot.get_file(message.document.file_id)
    downloaded_file = bot.download_file(file_info.file_path)
    process_and_send(message.chat.id, downloaded_file.decode("utf-8"))

# --------- Логика Webhook через Flask ---------

@app.route('/' + TOKEN, methods=['POST'])
def getMessage():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

@app.route("/")
def webhook():
    bot.remove_webhook()
    # Устанавливаем вебхук на URL вашего спейса
    bot.set_webhook(url=APP_URL + '/' + TOKEN)
    return "Webhook set successfully!", 200

if __name__ == "__main__":
    # Hugging Face слушает порт 7860
    app.run(host="0.0.0.0", port=7860)