import sqlite3
from datetime import datetime

DB = "memory.db"


def _connect():
    conn = sqlite3.connect(DB)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS reports "
        "(id INTEGER PRIMARY KEY, topic TEXT, report TEXT, created TEXT)"
    )
    return conn


def save_report(topic: str, report: str) -> None:
    """Save an approved report."""
    with _connect() as conn:
        conn.execute(
            "INSERT INTO reports (topic, report, created) VALUES (?, ?, ?)",
            (topic, report, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )


def past_reports(limit: int = 3) -> list:
    """Return the most recent saved reports as (topic, report, created)."""
    with _connect() as conn:
        return conn.execute(
            "SELECT topic, report, created FROM reports "
            "ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()


if __name__ == "__main__":
    save_report("Test topic", "This is a test report.")
    for topic, report, created in past_reports():
        print(created, "|", topic, "|", report)