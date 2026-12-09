
import sqlite3

import database


def test_new_user_gets_1000_balance(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()
    database.save_user(123, "Test", "User")

    assert database.get_balance(123) == 1000


def test_existing_user_balance_is_not_reset(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()
    database.save_user(123, "Test", "User")

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "UPDATE users SET balance = 500 WHERE telegram_id = 123"
        )

    database.save_user(123, "Updated", "User")

    assert database.get_balance(123) == 500


def test_get_balance_returns_none_for_unknown_user(
    tmp_path, monkeypatch
):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()

    assert database.get_balance(999) is None


def test_old_database_gets_balance_column(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE users (
                telegram_id INTEGER PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL
            )
        """)
        conn.execute("""
            INSERT INTO users (telegram_id, first_name, last_name)
            VALUES (123, 'Old', 'User')
        """)

    database.init_db()

    assert database.get_balance(123) == 1000

def test_new_user_is_not_verified(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()
    database.save_user(123, "Test", "User")

    assert database.is_user_verified(123) is False


def test_verify_user_saves_phone_number(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()
    database.save_user(123, "Test", "User")

    result = database.verify_user(123, "+77001234567")

    assert result is True
    assert database.is_user_verified(123) is True
    assert database.get_phone_number(123) == "+77001234567"


def test_unknown_user_cannot_be_verified(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()

    assert database.verify_user(999, "+77001234567") is False
    assert database.is_user_verified(999) is False



def test_profile_update_preserves_verification(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()
    database.save_user(123, "Test", "User")
    database.verify_user(123, "+77001234567")

    database.save_user(123, "Updated", "Name")

    assert database.get_user(123) == ("Updated", "Name")
    assert database.is_user_verified(123) is True
    assert database.get_phone_number(123) == "+77001234567"
    assert database.get_balance(123) == 1000


def test_get_user_by_phone_finds_user(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()
    database.save_user(123, "Test", "User")
    database.verify_user(123, "+77001234567")

    recipient = database.get_user_by_phone("+77001234567")

    assert recipient is not None
    assert recipient[0] == 123
    assert recipient[1] == "Test"
    assert recipient[2] == "User"
    assert recipient[4] == 1


def test_get_user_by_phone_returns_none_for_unknown_number(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()

    recipient = database.get_user_by_phone("+77009999999")

    assert recipient is None


def test_get_user_by_phone_without_plus(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()
    database.save_user(123, "Test", "User")
    database.verify_user(123, "+77001234567")

    recipient = database.get_user_by_phone("77001234567")

    assert recipient is not None
    assert recipient[0] == 123

def prepare_transfer_users(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_NAME", str(db_path))

    database.init_db()

    database.save_user(123, "Test", "Sender")
    database.save_user(456, "Test", "Recipient")

    database.verify_user(123, "+77001111111")
    database.verify_user(456, "+77002222222")

    return db_path


def test_successful_transfer(tmp_path, monkeypatch):
    prepare_transfer_users(tmp_path, monkeypatch)

    result = database.transfer_money(123, 456, 300)

    assert result is True
    assert database.get_balance(123) == 700
    assert database.get_balance(456) == 1300


def test_transfer_insufficient_balance(tmp_path, monkeypatch):
    prepare_transfer_users(tmp_path, monkeypatch)

    result = database.transfer_money(123, 456, 1500)

    assert result is False
    assert database.get_balance(123) == 1000
    assert database.get_balance(456) == 1000


def test_transfer_to_unverified_recipient(tmp_path, monkeypatch):
    db_path = prepare_transfer_users(tmp_path, monkeypatch)

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "UPDATE users SET is_verified = 0 WHERE telegram_id = 456"
        )

    result = database.transfer_money(123, 456, 300)

    assert result is False
    assert database.get_balance(123) == 1000
    assert database.get_balance(456) == 1000


def test_transfer_to_self(tmp_path, monkeypatch):
    prepare_transfer_users(tmp_path, monkeypatch)

    result = database.transfer_money(123, 123, 300)

    assert result is False
    assert database.get_balance(123) == 1000


def test_transfer_invalid_amount(tmp_path, monkeypatch):
    prepare_transfer_users(tmp_path, monkeypatch)

    for amount in (0, -100, 10.5, "100"):
        assert database.transfer_money(123, 456, amount) is False

    assert database.get_balance(123) == 1000
    assert database.get_balance(456) == 1000


def test_transfer_rollback(tmp_path, monkeypatch):
    db_path = prepare_transfer_users(tmp_path, monkeypatch)

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TRIGGER fail_recipient_update
            BEFORE UPDATE OF balance ON users
            WHEN OLD.telegram_id = 456
            BEGIN
                SELECT RAISE(ABORT, 'Transfer failed');
            END;
        """)

    result = database.transfer_money(123, 456, 300)

    assert result is False
    assert database.get_balance(123) == 1000
    assert database.get_balance(456) == 1000


def test_transaction_history_after_transfer(tmp_path, monkeypatch):
    prepare_transfer_users(tmp_path, monkeypatch)

    assert database.transfer_money(123, 456, 300) is True

    sender_history = database.get_transaction_history(123)
    recipient_history = database.get_transaction_history(456)

    assert len(sender_history) == 1
    assert len(recipient_history) == 1
    assert sender_history[0][:3] == (123, 456, 300)
    assert sender_history == recipient_history


def test_failed_transfer_not_in_history(tmp_path, monkeypatch):
    prepare_transfer_users(tmp_path, monkeypatch)

    assert database.transfer_money(123, 456, 1500) is False

    assert database.get_transaction_history(123) == []
    assert database.get_transaction_history(456) == []


def test_transaction_history_limit(tmp_path, monkeypatch):
    prepare_transfer_users(tmp_path, monkeypatch)

    for amount in (100, 200, 300):
        assert database.transfer_money(123, 456, amount) is True

    history = database.get_transaction_history(123, limit=2)

    assert len(history) == 2
    assert history[0][2] == 300
    assert history[1][2] == 200


def test_transaction_history_privacy(tmp_path, monkeypatch):
    prepare_transfer_users(tmp_path, monkeypatch)

    database.save_user(789, "Other", "User")

    assert database.transfer_money(123, 456, 100) is True
    assert database.get_transaction_history(789) == []


def test_transaction_history_date_filter(tmp_path, monkeypatch):
    db_path = prepare_transfer_users(tmp_path, monkeypatch)

    assert database.transfer_money(123, 456, 100) is True
    assert database.transfer_money(123, 456, 200) is True

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "UPDATE transactions SET created_at = ? WHERE amount = ?",
            ("2026-12-01 10:00:00", 100)
        )
        conn.execute(
            "UPDATE transactions SET created_at = ? WHERE amount = ?",
            ("2026-12-09 10:00:00", 200)
        )

    history = database.get_transaction_history(
        123,
        start_date="2026-12-09",
        end_date="2026-12-09"
    )

    assert len(history) == 1
    assert history[0][2] == 200


def test_transfer_rollback_on_history_failure(tmp_path, monkeypatch):
    db_path = prepare_transfer_users(tmp_path, monkeypatch)

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TRIGGER fail_transaction_insert
            BEFORE INSERT ON transactions
            BEGIN
                SELECT RAISE(ABORT, 'History failed');
            END;
        """)

    assert database.transfer_money(123, 456, 300) is False
    assert database.get_balance(123) == 1000
    assert database.get_balance(456) == 1000
    assert database.get_transaction_history(123) == []
