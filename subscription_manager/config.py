import os

class Config:
    # ── MySQL connection ──────────────────────────────────────────────────────
    MYSQL_HOST     = os.getenv("MYSQL_HOST",     "localhost")
    MYSQL_PORT     = int(os.getenv("MYSQL_PORT", 3306))
    MYSQL_USER     = os.getenv("MYSQL_USER",     "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "admin")
    MYSQL_DB       = os.getenv("MYSQL_DB",       "subscriptionmanager")

    # ── Flask ─────────────────────────────────────────────────────────────────
    SECRET_KEY  = os.getenv("SECRET_KEY", "change-me-in-production")
    DEBUG       = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    JSON_SORT_KEYS = False
