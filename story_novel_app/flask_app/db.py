import sqlite3
from flask import current_app, g
from pathlib import Path

# -------------------------------------------------------
# Full SQL schema (based on your ERD) 
# -------------------------------------------------------
SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS user (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    bio TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS post (
    post_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT,
    content TEXT,
    estimated_read_time INTEGER DEFAULT 0,
    views INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS comment (
    comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER,
    user_id INTEGER,
    description TEXT,
    vote_type TEXT CHECK(vote_type IN ('up', 'down')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id) REFERENCES post(post_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS like (
    user_id INTEGER,
    post_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, post_id),
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE,
    FOREIGN KEY (post_id) REFERENCES post(post_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS comment_like (
    user_id INTEGER,
    comment_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, comment_id),
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE,
    FOREIGN KEY (comment_id) REFERENCES comment(comment_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS bookmark (
    user_id INTEGER,
    post_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, post_id),
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE,
    FOREIGN KEY (post_id) REFERENCES post(post_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tag (
    tag_id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER,
    tag_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id) REFERENCES post(post_id) ON DELETE CASCADE,
    UNIQUE (post_id, tag_name)
);

CREATE TABLE IF NOT EXISTS report (
    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER,
    comment_id INTEGER,
    reporter_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id) REFERENCES post(post_id) ON DELETE SET NULL,
    FOREIGN KEY (comment_id) REFERENCES comment(comment_id) ON DELETE SET NULL,
    FOREIGN KEY (reporter_id) REFERENCES user(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS follow (
    follower_id INTEGER NOT NULL,
    following_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (follower_id, following_id),
    FOREIGN KEY (follower_id) REFERENCES user(user_id) ON DELETE CASCADE,
    FOREIGN KEY (following_id) REFERENCES user(user_id) ON DELETE CASCADE,
    CHECK (follower_id != following_id)
);
"""

# -------------------------------------------------------
# Connection Helpers
# -------------------------------------------------------

def get_db():
    """
    Returns a database connection for the current app context.
    Uses Flask's `g` to store the connection for the request.
    """
    if 'db' not in g:
        db_path = current_app.config['DATABASE_PATH']
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row  # enable dict-like access
        g.db.execute("PRAGMA foreign_keys = ON;")  # enforce FK constraints
    return g.db


def close_db(e=None):
    """
    Closes the database connection at the end of the request.
    """
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_app(app):
    """
    Registers the teardown handler for app context.
    """
    app.teardown_appcontext(close_db)


# -------------------------------------------------------
# Database Initialization
# -------------------------------------------------------

def init_db():
    """
    Initializes the database by executing the schema SQL.
    Creates all tables if they don't exist.
    """
    db = get_db()
    db.executescript(SCHEMA_SQL)
    db.commit()

    # Ensure suspended_until column exists on user table
    existing_columns = db.execute("PRAGMA table_info(user)").fetchall()
    if not any(col[1] == "suspended_until" for col in existing_columns):
        db.execute("ALTER TABLE user ADD COLUMN suspended_until TIMESTAMP")
        db.commit()

    # Ensure follow table exists (for backward compatibility)
    try:
        db.execute("SELECT 1 FROM follow LIMIT 1")
    except sqlite3.OperationalError:
        db.execute("""
            CREATE TABLE IF NOT EXISTS follow (
                follower_id INTEGER NOT NULL,
                following_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (follower_id, following_id),
                FOREIGN KEY (follower_id) REFERENCES user(user_id) ON DELETE CASCADE,
                FOREIGN KEY (following_id) REFERENCES user(user_id) ON DELETE CASCADE,
                CHECK (follower_id != following_id)
            )
        """)
        db.commit()

    print("Database initialized successfully.")


# -------------------------------------------------------
# Utility Functions
# -------------------------------------------------------

def query_db(query, args=(), one=False):
    """
    Executes a SELECT query and returns results as dictionaries.
    """
    db = get_db()
    cur = db.execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    """
    Executes an INSERT, UPDATE, or DELETE query.
    """
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    cur.close()
