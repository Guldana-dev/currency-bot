import os

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TOKEN:
    raise ValueError("Токен не найден!")

INITIAL_BALANCE = 1000

TRANSACTION_HISTORY_LIMIT = 10
