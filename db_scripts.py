import sqlite3
import hashlib
from settings import *

conn = None
cursor = None


def open_db():
    global conn, cursor
    conn = sqlite3.connect(PATH_DB)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('PRAGMA foreign_keys = ON')


def close_db():
    if cursor:
        cursor.close()
    if conn:
        conn.close()


def execute(query, params=None):
    if params is None:
        cursor.execute(query)
    else:
        cursor.execute(query, params)
    conn.commit()


# ── Створення таблиць ──────────────────────────────────────────────────────────

def create_tables():
    open_db()

    execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT,
            image      TEXT,
            login      TEXT NOT NULL UNIQUE,
            password   TEXT NOT NULL,
            description_short TEXT,
            description TEXT
        )
    ''')

    execute('''
        CREATE TABLE IF NOT EXISTS campaigns (
            campaign_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id        INTEGER NOT NULL,
            title          TEXT NOT NULL,
            description    TEXT NOT NULL,
            story          TEXT,
            target_amount  REAL NOT NULL,
            current_amount REAL DEFAULT 0,
            image          TEXT,
            card_number    TEXT,
            card_holder    TEXT,
            bank_name      TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
    ''')

    execute('''
        CREATE TABLE IF NOT EXISTS donations (
            donation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id INTEGER NOT NULL,
            donor_name  TEXT DEFAULT 'Анонім',
            amount      REAL NOT NULL,
            comment     TEXT,
            donated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (campaign_id) REFERENCES campaigns(campaign_id) ON DELETE CASCADE
        )
    ''')

    close_db()


# ── Користувачі ────────────────────────────────────────────────────────────────

def register_user(name, login, password):
    hashed = hashlib.sha256(password.encode()).hexdigest()
    try:
        open_db()
        execute('INSERT INTO users (name, login, password) VALUES (?, ?, ?)', [name, login, hashed])
        close_db()
        return True
    except sqlite3.IntegrityError:
        close_db()
        return False


def check_credentials(login, password):
    hashed = hashlib.sha256(password.encode()).hexdigest()
    open_db()
    cursor.execute('SELECT * FROM users WHERE login = ? AND password = ?', [login, hashed])
    user = cursor.fetchone()
    close_db()
    return user


def get_user_by_id(user_id):
    open_db()
    cursor.execute('SELECT * FROM users WHERE user_id = ?', [user_id])
    user = cursor.fetchone()
    close_db()
    return user


# ── Збори ──────────────────────────────────────────────────────────────────────

def get_all_campaigns():
    """Всі збори з логіном автора (для головної сторінки)."""
    open_db()
    cursor.execute('''
        SELECT c.*, u.login
        FROM campaigns c
        JOIN users u ON c.user_id = u.user_id
        ORDER BY c.campaign_id DESC
    ''')
    campaigns = cursor.fetchall()
    close_db()
    return campaigns


def get_campaign(campaign_id):
    """Один збір з логіном автора (для сторінки збору)."""
    open_db()
    cursor.execute('''
        SELECT c.*, u.login
        FROM campaigns c
        JOIN users u ON c.user_id = u.user_id
        WHERE c.campaign_id = ?
    ''', [campaign_id])
    campaign = cursor.fetchone()
    close_db()
    return campaign


def get_campaign_by_user(user_id):
    """Збір конкретного користувача (для /my-campaign)."""
    open_db()
    cursor.execute('''
        SELECT c.*, u.login
        FROM campaigns c
        JOIN users u ON c.user_id = u.user_id
        WHERE c.user_id = ?
    ''', [user_id])
    campaign = cursor.fetchone()
    close_db()
    return campaign


def create_campaign(user_id, title, description, story, target_amount,
                    image, card_number, card_holder, bank_name):
    open_db()
    execute('''
        INSERT INTO campaigns
            (user_id, title, description, story, target_amount, image, card_number, card_holder, bank_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', [user_id, title, description, story, target_amount,
          image, card_number, card_holder, bank_name])
    close_db()


def update_campaign(campaign_id, title, description, story, target_amount,
                    image, card_number, card_holder, bank_name):
    open_db()
    if image:
        execute('''
            UPDATE campaigns
            SET title=?, description=?, story=?, target_amount=?,
                image=?, card_number=?, card_holder=?, bank_name=?
            WHERE campaign_id=?
        ''', [title, description, story, target_amount,
              image, card_number, card_holder, bank_name, campaign_id])
    else:
        execute('''
            UPDATE campaigns
            SET title=?, description=?, story=?, target_amount=?,
                card_number=?, card_holder=?, bank_name=?
            WHERE campaign_id=?
        ''', [title, description, story, target_amount,
              card_number, card_holder, bank_name, campaign_id])
    close_db()


# ── Донати ─────────────────────────────────────────────────────────────────────

def get_donations(campaign_id):
    open_db()
    cursor.execute('''
        SELECT * FROM donations
        WHERE campaign_id = ?
        ORDER BY donated_at DESC
    ''', [campaign_id])
    donations = cursor.fetchall()
    close_db()
    return donations


def add_donation(campaign_id, donor_name, amount, comment):
    open_db()
    execute('''
        INSERT INTO donations (campaign_id, donor_name, amount, comment)
        VALUES (?, ?, ?, ?)
    ''', [campaign_id, donor_name or 'Анонім', amount, comment])
    execute('''
        UPDATE campaigns
        SET current_amount = current_amount + ?
        WHERE campaign_id = ?
    ''', [amount, campaign_id])
    close_db()


if __name__ == '__main__':
    create_tables()
    print('Таблиці створено.')
