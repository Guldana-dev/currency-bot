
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


def test_transaction_history_empty():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text=bot.TRANSACTION_HISTORY,
    )

    try:
        with (
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot, "get_transaction_history", return_value=[]) as mock_history,
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.show_transaction_history(message)

            mock_history.assert_called_once_with(
                12345, limit=bot.TRANSACTION_HISTORY_LIMIT + 1
            )

            assert "пока нет операций" in mock_send.call_args.args[1]

    finally:
        bot.clear_user_state(12345)


def test_transaction_history_shows_operations():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text=bot.TRANSACTION_HISTORY,
    )

    transactions = [
        (12345, 67890, 300, "2026-12-09 10:00:00"),
        (67890, 12345, 500, "2026-12-09 09:00:00"),
    ]

    try:
        with (
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot, "get_transaction_history", return_value=transactions),
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.show_transaction_history(message)

            text = mock_send.call_args.args[1]

            assert "Перевод" in text
            assert "-300" in text
            assert "Поступление" in text
            assert "+500" in text

    finally:
        bot.clear_user_state(12345)


def test_unverified_user_cannot_view_history():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text=bot.TRANSACTION_HISTORY,
    )

    try:
        with (
            patch.object(bot, "is_user_verified", return_value=False),
            patch.object(bot, "get_transaction_history") as mock_history,
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.show_transaction_history(message)

            mock_history.assert_not_called()
            mock_send.assert_called_once()

    finally:
        bot.clear_user_state(12345)


def test_transaction_history_private_only():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100123, type="group"),
        from_user=SimpleNamespace(id=12345),
        text=bot.TRANSACTION_HISTORY,
    )

    with (
        patch.object(bot, "get_transaction_history") as mock_history,
        patch.object(bot.bot, "send_message"),
    ):
        bot.show_transaction_history(message)

        mock_history.assert_not_called()


def test_history_period_start():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text=bot.HISTORY_PERIOD,
    )

    try:
        with (
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.start_history_period(message)

            assert bot.user_states[12345] == "history_start_date"
            assert "ДД.ММ.ГГГГ" in mock_send.call_args.args[1]

    finally:
        bot.clear_user_state(12345)


def test_history_invalid_start_date():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text="31.02.2026",
    )

    bot.user_states[12345] = "history_start_date"

    try:
        with patch.object(bot.bot, "send_message") as mock_send:
            bot.history_start_date(message)

            assert bot.user_states[12345] == "history_start_date"
            assert "12345_history_start" not in bot.user_states
            mock_send.assert_called_once()

    finally:
        bot.clear_user_state(12345)


def test_history_end_date_before_start():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text="01.12.2026",
    )

    bot.user_states[12345] = "history_end_date"
    bot.user_states["12345_history_start"] = "2026-12-09"

    try:
        with (
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot, "get_transaction_history") as mock_history,
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.history_end_date(message)

            mock_history.assert_not_called()
            mock_send.assert_called_once()
            assert bot.user_states[12345] == "history_end_date"

    finally:
        bot.clear_user_state(12345)


def test_history_csv_export():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text="09.12.2026",
    )

    bot.user_states[12345] = "history_end_date"
    bot.user_states["12345_history_start"] = "2026-12-01"

    transactions = [
        (12345, 67890, 300, "2026-12-09 10:00:00"),
        (67890, 12345, 500, "2026-12-08 09:00:00"),
    ]

    try:
        with (
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot, "get_transaction_history", return_value=transactions) as mock_history,
            patch.object(bot.bot, "send_document") as mock_document,
        ):
            bot.history_end_date(message)

            mock_history.assert_called_once_with(
                12345,
                start_date="2026-12-01",
                end_date="2026-12-09"
            )

            mock_document.assert_called_once()

            document = mock_document.call_args.args[1]
            content = document.getvalue().decode("utf-8-sig")

            assert document.name.endswith(".csv")
            assert "Перевод;-300" in content
            assert "Поступление;500" in content
            assert 12345 not in bot.user_states
            assert "12345_history_start" not in bot.user_states

    finally:
        bot.clear_user_state(12345)


def test_history_period_cancellation():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text=bot.MAIN_MENU,
    )

    bot.user_states[12345] = "history_end_date"
    bot.user_states["12345_history_start"] = "2026-12-01"

    try:
        with patch.object(bot.bot, "send_message"):
            bot.return_to_main_menu(message)

            assert 12345 not in bot.user_states
            assert "12345_history_start" not in bot.user_states

    finally:
        bot.clear_user_state(12345)


def test_history_suggests_period_when_limit_exceeded():
    message = SimpleNamespace(
        chat=SimpleNamespace(id=12345, type="private"),
        from_user=SimpleNamespace(id=12345),
        text=bot.TRANSACTION_HISTORY,
    )

    transactions = [
        (12345, 67890, 100, "2026-12-09 10:00:00")
        for _ in range(11)
    ]

    try:
        with (
            patch.object(bot, "TRANSACTION_HISTORY_LIMIT", 10),
            patch.object(bot, "is_user_verified", return_value=True),
            patch.object(bot, "get_transaction_history", return_value=transactions),
            patch.object(bot.bot, "send_message") as mock_send,
        ):
            bot.show_transaction_history(message)

            text = mock_send.call_args.args[1]

            assert text.count("Перевод:") == 10
            assert "Есть более ранние операции" in text
            assert "Выбери период" in text

    finally:
        bot.clear_user_state(12345)
