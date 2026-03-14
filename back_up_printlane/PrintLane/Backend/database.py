import sqlite3

print("LOADED DATABASE.PY FROM:", __file__)

DB_NAME = "database.db"


def connect():
    return sqlite3.connect(DB_NAME)


def initialize_database():
    conn = connect()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            wallet_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            student_id TEXT NOT NULL UNIQUE,
            course TEXT NOT NULL,
            balance REAL DEFAULT 0,
            pin TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            event_type TEXT NOT NULL,
            description TEXT NOT NULL,
            details TEXT
        )
    """)

    conn.commit()
    conn.close()


def update_wallet_balance(wallet_id, new_balance):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        UPDATE users
        SET balance = ?
        WHERE wallet_id = ?
    """, (new_balance, wallet_id))

    conn.commit()
    conn.close()


def add_log(event_type, description, details=""):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        INSERT INTO logs (event_type, description, details)
        VALUES (?, ?, ?)
    """, (event_type, description, details))

    conn.commit()
    conn.close()


def get_recent_logs(limit=200):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        SELECT timestamp, event_type, description, details
        FROM logs
        ORDER BY log_id DESC
        LIMIT ?
    """, (limit,))

    rows = c.fetchall()
    conn.close()
    return rows

def initialize_admin_table():
    conn = connect()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
            pin TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def get_admin_count():
    conn = connect()
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM admins")
    count = c.fetchone()[0]

    conn.close()
    return count


def create_admins(pins):
    conn = connect()
    c = conn.cursor()

    c.execute("DELETE FROM admins")

    for pin in pins:
        c.execute("INSERT INTO admins (pin) VALUES (?)", (pin,))

    conn.commit()
    conn.close()


def verify_admin_pin(pin):
    conn = connect()
    c = conn.cursor()

    c.execute("SELECT pin FROM admins WHERE admin_id = 1")
    result = c.fetchone()

    conn.close()

    return bool(result and result[0] == pin)


def update_admin_pin(new_pin):
    conn = connect()
    c = conn.cursor()

    c.execute("SELECT admin_id FROM admins WHERE admin_id = 1")
    row = c.fetchone()

    if row:
        c.execute("""
            UPDATE admins
            SET pin = ?
            WHERE admin_id = 1
        """, (new_pin,))
    else:
        c.execute("""
            INSERT INTO admins (admin_id, pin)
            VALUES (1, ?)
        """, (new_pin,))

    conn.commit()
    conn.close()


def get_all_wallets():
    conn = connect()
    c = conn.cursor()

    c.execute("""
        SELECT wallet_id, name, student_id, course, balance
        FROM users
        ORDER BY wallet_id ASC
    """)

    rows = c.fetchall()
    conn.close()
    return rows


def get_wallet_by_student_id(student_id):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        SELECT wallet_id, name, student_id, course, balance, pin
        FROM users
        WHERE student_id = ?
    """, (student_id,))

    row = c.fetchone()
    conn.close()
    return row


def create_wallet(name, student_id, course, balance=0, pin=None):
    conn = connect()
    c = conn.cursor()

    try:
        c.execute("""
            INSERT INTO users (name, student_id, course, balance, pin)
            VALUES (?, ?, ?, ?, ?)
        """, (name, student_id, course, balance, pin))

        conn.commit()
        return "success"

    except sqlite3.IntegrityError:
        return "exists"

    finally:
        conn.close()


def update_wallet_info(wallet_id, name, student_id, course):
    conn = connect()
    c = conn.cursor()

    try:
        c.execute("""
            UPDATE users
            SET name = ?, student_id = ?, course = ?
            WHERE wallet_id = ?
        """, (name, student_id, course, wallet_id))

        conn.commit()
        return "success"

    except sqlite3.IntegrityError:
        return "exists"

    finally:
        conn.close()


def add_balance(wallet_id, amount):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        UPDATE users
        SET balance = balance + ?
        WHERE wallet_id = ?
    """, (amount, wallet_id))

    conn.commit()
    conn.close()


def deduct_balance(wallet_id, amount):
    conn = connect()
    c = conn.cursor()

    c.execute("SELECT balance FROM users WHERE wallet_id = ?", (wallet_id,))
    row = c.fetchone()

    if not row:
        conn.close()
        return "not_found"

    current_balance = row[0]

    if current_balance < amount:
        conn.close()
        return "insufficient"

    c.execute("""
        UPDATE users
        SET balance = balance - ?
        WHERE wallet_id = ?
    """, (amount, wallet_id))

    conn.commit()
    conn.close()
    return "success"


def reset_wallet_pin(wallet_id):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        UPDATE users
        SET pin = NULL
        WHERE wallet_id = ?
    """, (wallet_id,))

    conn.commit()
    conn.close()


def set_wallet_pin(student_id, pin):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        UPDATE users
        SET pin = ?
        WHERE student_id = ?
    """, (pin, student_id))

    conn.commit()
    conn.close()


def verify_wallet_pin(student_id, pin):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        SELECT pin
        FROM users
        WHERE student_id = ?
    """, (student_id,))

    row = c.fetchone()
    conn.close()

    if not row:
        return "not_found"

    saved_pin = row[0]

    if saved_pin is None or saved_pin == "":
        return "no_pin"

    if saved_pin == pin:
        return "success"

    return "invalid"


def delete_wallet(wallet_id):
    conn = connect()
    c = conn.cursor()

    c.execute("DELETE FROM users WHERE wallet_id = ?", (wallet_id,))

    conn.commit()
    conn.close()


def get_wallet_by_id(wallet_id):
    conn = connect()
    c = conn.cursor()

    c.execute("""
        SELECT wallet_id, name, student_id, course, balance, pin
        FROM users
        WHERE wallet_id = ?
    """, (wallet_id,))

    row = c.fetchone()
    conn.close()
    return row