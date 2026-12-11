
from telebot import types

# Названия кнопок
USD = "🇺🇸 USD"
EUR = "🇪🇺 EUR"
RUB = "🇷🇺 RUB"
CNY = "🇨🇳 CNY"

OTHER_CURRENCY = "🔄 Другая валюта"
ANOTHER_AMOUNT = "🔢 Ещё сумма"
MAIN_MENU = "🏠 Главное меню"

PROFILE = "👤 Мой профиль"
BALANCE = "💰 Баланс"
TRANSFER = "💸 Перевод"
TRANSACTION_HISTORY = "📋 История операций"
HISTORY_PERIOD = "📅 Выбрать период"
EDIT_PROFILE = "✏️ Изменить профиль"
BACK = "⬅️ Назад"

CURRENCIES = [USD, EUR, RUB, CNY]


# Клавиатура выбора валюты
def currency_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(USD, EUR, RUB, CNY)
    keyboard.add(MAIN_MENU)
    return keyboard


# Клавиатура после выбора валюты
def action_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(ANOTHER_AMOUNT, OTHER_CURRENCY)
    keyboard.add(MAIN_MENU)
    return keyboard


# Главное меню
def main_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(PROFILE, BALANCE)
    keyboard.add(TRANSFER, TRANSACTION_HISTORY)
    keyboard.add(USD, EUR, RUB, CNY)
    return keyboard



# Меню профиля
def profile_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(EDIT_PROFILE)
    keyboard.add(BACK)
    return keyboard

# Клавиатура подтверждения номера телефона
def phone_keyboard():
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=True
    )

    button = types.KeyboardButton(
        "📱 Подтвердить номер телефона",
        request_contact=True
    )

    keyboard.add(button)
    return keyboard

# Клавиатура для перевода денег
def transfer_keyboard():
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )
    keyboard.add(MAIN_MENU)
    return keyboard


# Клавиатура истории операций
def history_keyboard():
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(HISTORY_PERIOD)
    keyboard.add(MAIN_MENU)
    return keyboard
