import mysql.connector
from mysql.connector import pooling
from flask import g, current_app

_pool: pooling.MySQLConnectionPool | None = None


def init_db(app):
    """Create a connection pool once at startup."""
    global _pool
    cfg = {
        "host":     app.config["MYSQL_HOST"],
        "port":     app.config["MYSQL_PORT"],
        "user":     app.config["MYSQL_USER"],
        "password": app.config["MYSQL_PASSWORD"],
        "database": app.config["MYSQL_DB"],
    }
    _pool = pooling.MySQLConnectionPool(pool_name="subman", pool_size=10, **cfg)

    @app.teardown_appcontext
    def close_connection(exc):
        conn = g.pop("db_conn", None)
        if conn and conn.is_connected():
            conn.close()


def get_db():
    """Return (or create) a connection bound to the current request context."""
    if "db_conn" not in g:
        g.db_conn = _pool.get_connection()
    return g.db_conn


# ── helpers ───────────────────────────────────────────────────────────────────

def query(sql: str, params=None) -> list[dict]:
    """Execute a SELECT and return a list of row dicts."""
    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params or ())
    rows = cursor.fetchall()
    cursor.close()
    return rows


def execute(sql: str, params=None) -> int:
    """Execute INSERT / UPDATE / DELETE; return last-insert-id or rowcount."""
    conn   = get_db()
    cursor = conn.cursor()
    cursor.execute(sql, params or ())
    conn.commit()
    result = cursor.lastrowid or cursor.rowcount
    cursor.close()
    return result


def call_proc(name: str, args: list):
    """Call a stored procedure and return all result sets."""
    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.callproc(name, args)
    results = []
    for rs in cursor.stored_results():
        results.extend(rs.fetchall())
    conn.commit()
    cursor.close()
    return results
