
import sqlite3
from contextlib import closing
from config import INITIAL_BALANCE

DB_NAME = "bot.db"


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                balance INTEGER NOT NULL DEFAULT {INITIAL_BALANCE},
                phone_number TEXT,
                is_verified INTEGER NOT NULL DEFAULT 0
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                recipient_id INTEGER NOT NULL,
                amount INTEGER NOT NULL CHECK (amount > 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sender_id) REFERENCES users(telegram_id),
                FOREIGN KEY (recipient_id) REFERENCES users(telegram_id)
            )
        """)

        # Проверяем существующие колонки
        columns = conn.execute(
            "PRAGMA table_info(users)"
        ).fetchall()

        column_names = [column[1] for column in columns]

        # Добавляем баланс в старую базу
        if "balance" not in column_names:
            conn.execute(f"""
                ALTER TABLE users
                ADD COLUMN balance INTEGER NOT NULL DEFAULT {INITIAL_BALANCE}
            """)

        # Добавляем номер телефона
        if "phone_number" not in column_names:
            conn.execute("""
                ALTER TABLE users
                ADD COLUMN phone_number TEXT
            """)

        # Добавляем статус верификации
        if "is_verified" not in column_names:
            conn.execute("""
                ALTER TABLE users
                ADD COLUMN is_verified INTEGER NOT NULL DEFAULT 0
            """)


def get_user(telegram_id):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            """
            SELECT first_name, last_name
            FROM users
            WHERE telegram_id = ?
            """,
            (telegram_id,)
        )
        return cursor.fetchone()


def save_user(telegram_id, first_name, last_name):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            """
            INSERT INTO users (
                telegram_id, first_name, last_name, balance
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                first_name = excluded.first_name,
                last_name = excluded.last_name
            """,
            (telegram_id, first_name, last_name, INITIAL_BALANCE)
        )


def get_balance(telegram_id):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            """
            SELECT balance
            FROM users
            WHERE telegram_id = ?
            """,
            (telegram_id,)
        )
        result = cursor.fetchone()

        if result:
            return result[0]

        return None


def verify_user(telegram_id, phone_number):
    phone_number = phone_number.strip()

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            """
            UPDATE users
            SET phone_number = ?, is_verified = 1
            WHERE telegram_id = ?
            AND first_name != ''
            AND last_name != ''
            """,
            (phone_number, telegram_id)
        )

        return cursor.rowcount == 1


def is_user_verified(telegram_id):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            """
            SELECT is_verified
            FROM users
            WHERE telegram_id = ?
            """,
            (telegram_id,)
        )

        result = cursor.fetchone()

        return bool(result[0]) if result else False


def get_phone_number(telegram_id):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            """
            SELECT phone_number
            FROM users
            WHERE telegram_id = ?
            """,
            (telegram_id,)
        )

        result = cursor.fetchone()

        return result[0] if result else None


def get_user_by_phone(phone_number):
    phone_number = phone_number.strip().lstrip("+")

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            """
            SELECT telegram_id, first_name, last_name,
                   balance, is_verified
            FROM users
            WHERE LTRIM(phone_number, '+') = ?
            """,
            (phone_number,)
        )

        return cursor.fetchone()

def transfer_money(sender_id, recipient_id, amount):
    if sender_id == recipient_id or type(amount) is not int or amount <= 0:
        return False

    try:
        with closing(sqlite3.connect(DB_NAME)) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")

            sender = conn.execute(
                """
                SELECT balance, is_verified
                FROM users
                WHERE telegram_id = ?
                """,
                (sender_id,)
            ).fetchone()

            recipient = conn.execute(
                """
                SELECT is_verified
                FROM users
                WHERE telegram_id = ?
                """,
                (recipient_id,)
            ).fetchone()

            if sender is None or not sender[1]:
                return False

            if sender[0] < amount:
                return False

            if recipient is None or not recipient[0]:
                return False

            conn.execute(
                """
                UPDATE users
                SET balance = balance - ?
                WHERE telegram_id = ?
                """,
                (amount, sender_id)
            )

            conn.execute(
                """
                UPDATE users
                SET balance = balance + ?
                WHERE telegram_id = ?
                """,
                (amount, recipient_id)
            )

            conn.execute(
                """
                INSERT INTO transactions (
                    sender_id, recipient_id, amount
                )
                VALUES (?, ?, ?)
                """,
                (sender_id, recipient_id, amount)
            )

        return True

    except (sqlite3.Error, OverflowError):
        return False


def get_transaction_history(telegram_id, limit=None, start_date=None, end_date=None):
    with sqlite3.connect(DB_NAME) as conn:
        query = """
            SELECT sender_id, recipient_id, amount, created_at
            FROM transactions
            WHERE (sender_id = ? OR recipient_id = ?)
        """

        params = [telegram_id, telegram_id]

        if start_date is not None:
            query += " AND DATE(created_at) >= ?"
            params.append(start_date)

        if end_date is not None:
            query += " AND DATE(created_at) <= ?"
            params.append(end_date)

        query += " ORDER BY created_at DESC, id DESC"

        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)

        return conn.execute(query, params).fetchall()
