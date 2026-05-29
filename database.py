import sqlite3
import hashlib
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "game_organizer.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Tabela 1: Usuários
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Tabela 2: Jogos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            genre TEXT,
            platform TEXT,
            cover_url TEXT,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'wishlist',
            rating INTEGER DEFAULT 0,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Tabela 3: Jogos importados da web
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS imported_games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            genre TEXT,
            platform TEXT,
            description TEXT,
            release_date TEXT,
            rating_external REAL,
            source_url TEXT,
            imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# ─── USERS ────────────────────────────────────────────────────────────────────

def create_user(username, password):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hash_password(password))
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user_by_username(username):
    conn = get_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    return user


def authenticate_user(username, password):
    user = get_user_by_username(username)
    if user and user["password_hash"] == hash_password(password):
        return user
    return None


def get_all_users():
    conn = get_connection()
    users = conn.execute("SELECT id, username, created_at FROM users").fetchall()
    conn.close()
    return users


def update_user_password(user_id, new_password):
    conn = get_connection()
    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_password(new_password), user_id)
    )
    conn.commit()
    conn.close()


def delete_user(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM games WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM imported_games WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


# ─── GAMES ────────────────────────────────────────────────────────────────────

def get_games_by_status(user_id, status):
    conn = get_connection()
    games = conn.execute(
        "SELECT * FROM games WHERE user_id = ? AND status = ? ORDER BY updated_at DESC",
        (user_id, status)
    ).fetchall()
    conn.close()
    return games


def get_all_games(user_id):
    conn = get_connection()
    games = conn.execute(
        "SELECT * FROM games WHERE user_id = ? ORDER BY updated_at DESC",
        (user_id,)
    ).fetchall()
    conn.close()
    return games


def get_game_by_id(game_id, user_id):
    conn = get_connection()
    game = conn.execute(
        "SELECT * FROM games WHERE id = ? AND user_id = ?",
        (game_id, user_id)
    ).fetchone()
    conn.close()
    return game


def create_game(user_id, title, genre, platform, cover_url, description, status, rating, notes):
    conn = get_connection()
    conn.execute(
        """INSERT INTO games (user_id, title, genre, platform, cover_url, description, status, rating, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, title, genre, platform, cover_url, description, status, rating, notes)
    )
    conn.commit()
    conn.close()


def update_game(game_id, user_id, title, genre, platform, cover_url, description, status, rating, notes):
    conn = get_connection()
    conn.execute(
        """UPDATE games SET title=?, genre=?, platform=?, cover_url=?, description=?,
           status=?, rating=?, notes=?, updated_at=CURRENT_TIMESTAMP
           WHERE id=? AND user_id=?""",
        (title, genre, platform, cover_url, description, status, rating, notes, game_id, user_id)
    )
    conn.commit()
    conn.close()


def delete_game(game_id, user_id):
    conn = get_connection()
    conn.execute("DELETE FROM games WHERE id = ? AND user_id = ?", (game_id, user_id))
    conn.commit()
    conn.close()


def get_game_stats(user_id):
    conn = get_connection()
    stats = {}
    for status in ["wishlist", "upcoming", "in_progress", "completed"]:
        count = conn.execute(
            "SELECT COUNT(*) FROM games WHERE user_id = ? AND status = ?",
            (user_id, status)
        ).fetchone()[0]
        stats[status] = count
    conn.close()
    return stats


# ─── IMPORTED GAMES ──────────────────────────────────────────────────────────

def save_imported_games(user_id, games_list):
    conn = get_connection()
    for g in games_list:
        conn.execute(
            """INSERT INTO imported_games (user_id, title, genre, platform, description,
               release_date, rating_external, source_url)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, g.get("title", ""), g.get("genre", ""), g.get("platform", ""),
             g.get("description", ""), g.get("release_date", ""),
             g.get("rating_external", 0), g.get("source_url", ""))
        )
    conn.commit()
    conn.close()


def get_imported_games(user_id):
    conn = get_connection()
    games = conn.execute(
        "SELECT * FROM imported_games WHERE user_id = ? ORDER BY imported_at DESC",
        (user_id,)
    ).fetchall()
    conn.close()
    return games


def delete_imported_game(game_id, user_id):
    conn = get_connection()
    conn.execute(
        "DELETE FROM imported_games WHERE id = ? AND user_id = ?",
        (game_id, user_id)
    )
    conn.commit()
    conn.close()


def get_all_data_for_export(user_id):
    conn = get_connection()
    games = [dict(g) for g in conn.execute(
        "SELECT * FROM games WHERE user_id = ?", (user_id,)
    ).fetchall()]
    imported = [dict(g) for g in conn.execute(
        "SELECT * FROM imported_games WHERE user_id = ?", (user_id,)
    ).fetchall()]
    user = dict(conn.execute(
        "SELECT id, username, created_at FROM users WHERE id = ?", (user_id,)
    ).fetchone())
    conn.close()
    return {"user": user, "games": games, "imported_games": imported}
