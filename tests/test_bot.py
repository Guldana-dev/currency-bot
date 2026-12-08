
from types import SimpleNamespace
from unittest.mock import patch

import bot


def test_unverified_user_gets_phone_button():
    # Создаём ненастоящее сообщение Telegram
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text=bot.TRANSFER,
    )

    bot.user_states.clear()

    try:
        # Имитируем неподтверждённого пользователя
        with patch.object(bot, "is_user_verified", return_value=False), \
             patch.object(bot, "phone_keyboard") as mock_keyboard, \
             patch.object(bot.bot, "send_message") as mock_send:

            mock_keyboard.return_value = "TEST_PHONE_BUTTON"

            # Запускаем функцию перевода
            bot.start_transfer(message)

            # Проверяем состояние пользователя
            assert bot.user_states[12345] == "verify_phone"

            # Проверяем, что появилась нужная кнопка
            mock_keyboard.assert_called_once()

            assert mock_send.call_args.kwargs["reply_markup"] == (
                "TEST_PHONE_BUTTON"
            )

            # Проверяем текст сообщения
            assert "подтвердить" in mock_send.call_args.args[1]
    finally:
        bot.user_states.clear()

def test_transfer_insufficient_balance():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text="1500",
    )

    bot.user_states[12345] = "transfer_amount"
    bot.transfer_recipients[12345] = 67890

    try:
        with patch.object(bot, "get_balance", return_value=1000), \
             patch.object(bot.bot, "send_message") as mock_send:

            bot.validate_transfer_amount(message)

            assert "Недостаточно средств" in mock_send.call_args.args[1]

            assert bot.user_states[12345] == "transfer_amount"

    finally:
        bot.user_states.clear()
        bot.transfer_recipients.clear()

def test_transfer_invalid_amount():
    for amount in ["0", "-100"]:
        message = SimpleNamespace(
            chat=SimpleNamespace(id=12345),
            from_user=SimpleNamespace(id=12345),
            text=amount,
        )

        bot.user_states[12345] = "transfer_amount"

        try:
            with patch.object(
                bot.bot, "send_message"
            ) as mock_send:

                bot.validate_transfer_amount(message)

                assert "больше нуля" in mock_send.call_args.args[1]

        finally:
            bot.user_states.clear()
            bot.transfer_recipients.clear()

def test_transfer_invalid_text():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text="abc",
    )

    bot.user_states[12345] = "transfer_amount"

    try:
        with patch.object(
            bot.bot, "send_message"
        ) as mock_send:

            bot.validate_transfer_amount(message)

            assert "Введи целое число" in mock_send.call_args.args[1]

    finally:
        bot.user_states.clear()
        bot.transfer_recipients.clear()

def test_transfer_unavailable_recipient():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text="500",
    )

    bot.user_states[12345] = "transfer_amount"
    bot.transfer_recipients[12345] = 67890

    try:
        with patch.object(bot, "get_balance", return_value=1000), \
             patch.object(bot, "is_user_verified", return_value=False), \
             patch.object(bot.bot, "send_message") as mock_send:

            bot.validate_transfer_amount(message)

            assert "Получатель недоступен" in mock_send.call_args.args[1]

            assert 12345 not in bot.user_states
            assert 12345 not in bot.transfer_recipients

    finally:
        bot.user_states.clear()
        bot.transfer_recipients.clear()

def test_transfer_successful_validation():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text="500",
    )

    bot.user_states[12345] = "transfer_amount"
    bot.transfer_recipients[12345] = 67890

    try:
        with (
            patch.object(bot, "get_balance", return_value=1000),
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot, "get_user", return_value=("Test", "User")),
            patch.object(bot, "transfer_money", return_value=True) as mock_transfer,
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.validate_transfer_amount(message)

            mock_transfer.assert_called_once_with(12345, 67890, 500)

            assert mock_send.call_count == 2

            notification = mock_send.call_args_list[0]
            assert notification.args[0] == 67890
            assert "поступили средства" in notification.args[1]
            assert "Test User" in notification.args[1]
            assert "500" in notification.args[1]

            confirmation = mock_send.call_args_list[1]
            assert confirmation.args[0] == 12345
            assert "Перевод успешно выполнен" in confirmation.args[1]

            assert 12345 not in bot.user_states
            assert 12345 not in bot.transfer_recipients

    finally:
        bot.clear_user_state(12345)

def test_transfer_cancellation():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text=bot.MAIN_MENU,
    )

    bot.user_states[12345] = "transfer_amount"
    bot.transfer_recipients[12345] = 67890

    try:
        with patch.object(
            bot.bot, "send_message"
        ) as mock_send:

            bot.validate_transfer_amount(message)

            assert "Перевод отменён" in mock_send.call_args.args[1]

            assert 12345 not in bot.user_states
            assert 12345 not in bot.transfer_recipients

    finally:
        bot.user_states.clear()
        bot.transfer_recipients.clear()

def test_profile_clears_transfer_state():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text=bot.PROFILE,
    )

    bot.user_states[12345] = "transfer_phone"
    bot.transfer_recipients[12345] = 67890

    try:
        with (
            patch.object(bot, "get_user", return_value=("Test", "User")),
            patch.object(bot, "get_phone_number", return_value="+77001111111"),
            patch.object(bot, "get_balance", return_value=1000),
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.show_profile(message)

            assert 12345 not in bot.user_states
            assert 12345 not in bot.transfer_recipients
            assert "Твой профиль" in mock_send.call_args.args[1]

    finally:
        bot.clear_user_state(12345)


def test_back_clears_transfer_state():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text=bot.BACK,
    )

    bot.user_states[12345] = "transfer_phone"
    bot.transfer_recipients[12345] = 67890

    try:
        with patch.object(bot.bot, "send_message") as mock_send:
            bot.back_to_main(message)

            assert 12345 not in bot.user_states
            assert 12345 not in bot.transfer_recipients
            assert "Главное меню" in mock_send.call_args.args[1]

    finally:
        bot.clear_user_state(12345)


def test_edit_profile_clears_transfer_state():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text=bot.EDIT_PROFILE,
    )

    bot.user_states[12345] = "transfer_phone"
    bot.transfer_recipients[12345] = 67890

    try:
        with patch.object(bot.bot, "send_message") as mock_send:
            bot.edit_profile(message)

            assert bot.user_states[12345] == "register_first_name"
            assert 12345 not in bot.transfer_recipients
            assert "Введи новое имя" in mock_send.call_args.args[1]

    finally:
        bot.clear_user_state(12345)


def test_cancel_recipient_search():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text=bot.MAIN_MENU,
    )

    bot.user_states[12345] = "transfer_phone"
    bot.transfer_recipients[12345] = 67890

    try:
        with patch.object(bot.bot, "send_message") as mock_send:
            bot.find_transfer_recipient(message)

            assert 12345 not in bot.user_states
            assert 12345 not in bot.transfer_recipients
            assert "Главное меню" in mock_send.call_args.args[1]

    finally:
        bot.clear_user_state(12345)


def test_start_clears_transfer_state():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text="/start",
    )

    bot.user_states[12345] = "transfer_phone"
    bot.transfer_recipients[12345] = 67890

    try:
        with (
            patch.object(bot, "get_user", return_value=("Test", "User")),
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.start(message)

            assert 12345 not in bot.user_states
            assert 12345 not in bot.transfer_recipients
            assert "С возвращением" in mock_send.call_args.args[1]

    finally:
        bot.clear_user_state(12345)

def test_failed_transfer_does_not_notify_recipient():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text="500",
    )

    bot.user_states[12345] = "transfer_amount"
    bot.transfer_recipients[12345] = 67890

    try:
        with (
            patch.object(bot, "get_balance", return_value=1000),
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot, "transfer_money", return_value=False),
            patch.object(bot, "notify_transfer_recipient") as mock_notify,
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.validate_transfer_amount(message)

            mock_notify.assert_not_called()
            assert mock_send.call_count == 1
            assert "Не удалось выполнить перевод" in mock_send.call_args.args[1]

    finally:
        bot.clear_user_state(12345)


def test_notification_failure_does_not_break_transfer():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345),
        from_user=SimpleNamespace(id=12345),
        text="500",
    )

    bot.user_states[12345] = "transfer_amount"
    bot.transfer_recipients[12345] = 67890

    try:
        with (
            patch.object(bot, "get_balance", return_value=1000),
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot, "get_user", return_value=("Test", "User")),
            patch.object(bot, "transfer_money", return_value=True) as mock_transfer,
            patch.object(bot, "logger") as mock_logger,
            patch.object(
                bot.bot,
                "send_message",
                side_effect=[OSError("Network error"), None],
            ) as mock_send,
        ):
            bot.validate_transfer_amount(message)

            mock_transfer.assert_called_once_with(12345, 67890, 500)
            mock_logger.warning.assert_called_once()

            assert mock_send.call_count == 2
            assert "Перевод успешно выполнен" in mock_send.call_args.args[1]

            assert 12345 not in bot.user_states
            assert 12345 not in bot.transfer_recipients

    finally:
        bot.clear_user_state(12345)
