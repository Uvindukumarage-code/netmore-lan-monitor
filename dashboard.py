import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from database import get_connection, init_db, DB_NAME


HOST = "127.0.0.1"
PORT = 8080
HTML_FILE = Path(__file__).parent / "index.html"


def get_dashboard_data(db_name: str = DB_NAME) -> dict:
    """Fetches aggregated ping/port metrics and recent logs from SQLite."""
    with get_connection(db_name) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                device_name,
                host,
                COUNT(*) AS total_checks,
                SUM(CASE WHEN status = 'UP' THEN 1 ELSE 0 END) AS up_count,
                ROUND(AVG(CASE WHEN status = 'UP' THEN latency_ms END), 2) AS avg_latency,
                ROUND(MIN(CASE WHEN status = 'UP' THEN latency_ms END), 2) AS min_latency,
                ROUND(MAX(CASE WHEN status = 'UP' THEN latency_ms END), 2) AS max_latency,
                (
                    SELECT status FROM ping_logs p2
                    WHERE p2.host = ping_logs.host
                    ORDER BY id DESC LIMIT 1
                ) AS latest_status,
                MAX(timestamp) AS last_checked
            FROM ping_logs
            GROUP BY device_name, host
            ORDER BY device_name
        """)
        hosts = []
        for row in cursor.fetchall():
            uptime = round((row["up_count"] / row["total_checks"]) * 100, 1) if row["total_checks"] else 0.0
            hosts.append({
                "device_name": row["device_name"],
                "host": row["host"],
                "latest_status": row["latest_status"],
                "uptime_pct": uptime,
                "total_checks": row["total_checks"],
                "avg_latency": row["avg_latency"],
                "min_latency": row["min_latency"],
                "max_latency": row["max_latency"],
                "last_checked": row["last_checked"]
            })

        cursor.execute("""
            SELECT
                device_name,
                host,
                port,
                COUNT(*) AS total_checks,
                SUM(CASE WHEN status = 'OPEN' THEN 1 ELSE 0 END) AS open_count,
                ROUND(AVG(CASE WHEN status = 'OPEN' THEN latency_ms END), 2) AS avg_latency,
                (
                    SELECT status FROM port_logs p2
                    WHERE p2.host = port_logs.host AND p2.port = port_logs.port
                    ORDER BY id DESC LIMIT 1
                ) AS latest_status
            FROM port_logs
            GROUP BY device_name, host, port
            ORDER BY device_name, port
        """)
        ports = []
        for row in cursor.fetchall():
            avail = round((row["open_count"] / row["total_checks"]) * 100, 1) if row["total_checks"] else 0.0
            ports.append({
                "device_name": row["device_name"],
                "host": row["host"],
                "port": row["port"],
                "latest_status": row["latest_status"],
                "avail_pct": avail,
                "total_checks": row["total_checks"],
                "avg_latency": row["avg_latency"]
            })

        cursor.execute("""
            SELECT timestamp, device_name, host, status, latency_ms
            FROM ping_logs
            ORDER BY id DESC
            LIMIT 25
        """)
        recent_logs = [dict(r) for r in cursor.fetchall()]

    return {
        "hosts": hosts,
        "ports": ports,
        "recent_logs": recent_logs
    }


class DashboardHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html_file(self) -> None:
        if not HTML_FILE.exists():
            self._send_json({"error": "index.html not found"}, status=500)
            return
        body = HTML_FILE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            self._send_html_file()
        elif path == "/api/metrics":
            self._send_json(get_dashboard_data())
        elif path == "/api/discover":
            from discovery import scan_local_network
            devices = scan_local_network()
            self._send_json({"devices": devices})
        elif path.endswith((".jpg", ".jpeg", ".png")):
            img_path = Path(__file__).parent / path.lstrip("/")
            if img_path.exists():
                content_type = "image/png" if path.endswith(".png") else "image/jpeg"
                body = img_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self._send_json({"error": "Image not found"}, status=404)
        else:
            self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
     path = urlparse(self.path).path
     if path == "/api/scan":
         from main import load_targets, run_monitoring_cycle
         devices = load_targets()
         run_monitoring_cycle(devices)
         self._send_json({"status": "ok"})
     else:
         self._send_json({"error": "Not found"}, status=404)

    def log_message(self, format: str, *args) -> None:
        return


def start_dashboard(host: str = HOST, port: int = PORT) -> None:
    init_db()
    server = ThreadingHTTPServer((host, port), DashboardHandler)
    print(f"NetMore Dashboard running at http://{host}:{port}")
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down dashboard server...")
        server.server_close()


if __name__ == "__main__":
    start_dashboard()