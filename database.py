import sqlite3
from datetime import datetime

DB_NAME = "netmore.db"


def get_connection(db_name: str = DB_NAME) -> sqlite3.Connection:
    """Opens a connection to the local SQLite database."""
    conn = sqlite3.connect(db_name)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_name: str = DB_NAME) -> None:
    """Creates the monitoring tables if they do not already exist."""
    with get_connection(db_name) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ping_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                device_name TEXT NOT NULL,
                host TEXT NOT NULL,
                status TEXT NOT NULL,
                latency_ms REAL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS port_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                device_name TEXT NOT NULL,
                host TEXT NOT NULL,
                port INTEGER NOT NULL,
                status TEXT NOT NULL,
                latency_ms REAL
            )
        """)
        conn.commit()


def log_ping_result(device_name: str, host: str, status: str, latency_ms: float | None, db_name: str = DB_NAME) -> None:
    """Inserts a single ICMP ping check result into ping_logs."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_name) as conn:
        conn.execute(
            """
            INSERT INTO ping_logs (timestamp, device_name, host, status, latency_ms)
            VALUES (?, ?, ?, ?, ?)
            """,
            (timestamp, device_name, host, status, latency_ms)
        )
        conn.commit()


def log_port_result(device_name: str, host: str, port: int, status: str, latency_ms: float | None, db_name: str = DB_NAME) -> None:
    """Inserts a single TCP port check result into port_logs."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_name) as conn:
        conn.execute(
            """
            INSERT INTO port_logs (timestamp, device_name, host, port, status, latency_ms)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (timestamp, device_name, host, port, status, latency_ms)
        )
        conn.commit()


if __name__ == "__main__":
    init_db()
    print(f"Database '{DB_NAME}' initialized successfully.")