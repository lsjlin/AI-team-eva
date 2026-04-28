import os
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.environ.get('EVAL_DB_PATH', os.path.join(os.path.dirname(__file__), 'data', 'eval.db'))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'backend',
    is_manager BOOLEAN NOT NULL DEFAULT 0,
    must_change_pwd BOOLEAN NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS evaluations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    eval_type TEXT NOT NULL,
    evaluator_id INTEGER NOT NULL,
    dimension_id TEXT NOT NULL,
    score INTEGER NOT NULL DEFAULT 0,
    comment TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (evaluator_id) REFERENCES users(id),
    UNIQUE(user_id, eval_type, evaluator_id, dimension_id)
);
"""


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    conn.executescript(SCHEMA)
    # Create default manager account if not exists
    row = conn.execute("SELECT id FROM users WHERE username='admin'").fetchone()
    if not row:
        conn.execute(
            "INSERT INTO users (username, password_hash, name, role, is_manager, must_change_pwd) VALUES (?, ?, ?, ?, ?, ?)",
            ('admin', generate_password_hash('admin123'), '主管', 'backend', 1, 1)
        )
    conn.commit()
    conn.close()


def create_user(username, name, role, password, is_manager=False):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, name, role, is_manager, must_change_pwd) VALUES (?, ?, ?, ?, ?, ?)",
            (username, generate_password_hash(password), name, role, 1 if is_manager else 0, 0)
        )
        conn.commit()
        return conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()['id']
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def verify_user(username, password):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()
    if row and check_password_hash(row['password_hash'], password):
        return dict(row)
    return None


def get_user(user_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_users():
    conn = get_db()
    rows = conn.execute("SELECT * FROM users ORDER BY is_manager DESC, role, name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_user(user_id):
    conn = get_db()
    conn.execute("DELETE FROM evaluations WHERE user_id=? OR evaluator_id=?", (user_id, user_id))
    conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()


def change_password(user_id, new_password):
    conn = get_db()
    conn.execute(
        "UPDATE users SET password_hash=?, must_change_pwd=0 WHERE id=?",
        (generate_password_hash(new_password), user_id)
    )
    conn.commit()
    conn.close()


def reset_password(user_id, new_password):
    conn = get_db()
    conn.execute(
        "UPDATE users SET password_hash=?, must_change_pwd=1 WHERE id=?",
        (generate_password_hash(new_password), user_id)
    )
    conn.commit()
    conn.close()


def save_evaluation(user_id, eval_type, evaluator_id, dimension_id, score, comment):
    conn = get_db()
    conn.execute(
        "INSERT INTO evaluations (user_id, eval_type, evaluator_id, dimension_id, score, comment, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP) "
        "ON CONFLICT(user_id, eval_type, evaluator_id, dimension_id) "
        "DO UPDATE SET score=?, comment=?, updated_at=CURRENT_TIMESTAMP",
        (user_id, eval_type, evaluator_id, dimension_id, score, comment, score, comment)
    )
    conn.commit()
    conn.close()


def get_evaluations(user_id, eval_type):
    conn = get_db()
    rows = conn.execute(
        "SELECT dimension_id, score, comment FROM evaluations WHERE user_id=? AND eval_type=?",
        (user_id, eval_type)
    ).fetchall()
    conn.close()
    return {r['dimension_id']: {'score': r['score'], 'comment': r['comment']} for r in rows}


def get_all_evaluations():
    conn = get_db()
    rows = conn.execute(
        "SELECT e.*, u.name as user_name, u.role as user_role, ev.name as evaluator_name "
        "FROM evaluations e JOIN users u ON e.user_id=u.id JOIN users ev ON e.evaluator_id=ev.id "
        "ORDER BY u.role, u.name, e.eval_type, e.dimension_id"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]