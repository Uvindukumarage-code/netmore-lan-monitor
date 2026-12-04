from database import get_connection, DB_NAME


def generate_report(db_name: str = DB_NAME) -> None:
    """Queries SQLite logs and prints a formatted network health and uptime report."""
    with get_connection(db_name) as conn:
        cursor = conn.cursor()

        # 1. Aggregate ICMP Ping Metrics per Device
        cursor.execute("""
            SELECT
                device_name,
                host,
                COUNT(*) AS total_checks,
                SUM(CASE WHEN status = 'UP' THEN 1 ELSE 0 END) AS up_count,
                ROUND(AVG(CASE WHEN status = 'UP' THEN latency_ms END), 2) AS avg_latency,
                ROUND(MIN(CASE WHEN status = 'UP' THEN latency_ms END), 2) AS min_latency,
                ROUND(MAX(CASE WHEN status = 'UP' THEN latency_ms END), 2) AS max_latency
            FROM ping_logs
            GROUP BY device_name, host
            ORDER BY device_name
        """)
        ping_rows = cursor.fetchall()

        # 2. Aggregate TCP Port Availability Metrics per Service
        cursor.execute("""
            SELECT
                device_name,
                host,
                port,
                COUNT(*) AS total_checks,
                SUM(CASE WHEN status = 'OPEN' THEN 1 ELSE 0 END) AS open_count,
                ROUND(AVG(CASE WHEN status = 'OPEN' THEN latency_ms END), 2) AS avg_latency
            FROM port_logs
            GROUP BY device_name, host, port
            ORDER BY device_name, port
        """)
        port_rows = cursor.fetchall()

    print("\n" + "=" * 78)
    print("                      NETMORE NETWORK HEALTH REPORT")
    print("=" * 78)

    if not ping_rows:
        print("No monitoring data recorded yet. Run 'python main.py' first.")
        return

    print("\n[HOST REACHABILITY & LATENCY SUMMARY]")
    print(f"{'Device Name':<25} {'Host':<15} {'Uptime %':<10} {'Checks':<8} {'Avg / Min / Max (ms)'}")
    print("-" * 78)

    for row in ping_rows:
        uptime_pct = round((row["up_count"] / row["total_checks"]) * 100, 1)
        if row["avg_latency"] is not None:
            lat_str = f"{row['avg_latency']} / {row['min_latency']} / {row['max_latency']}"
        else:
            lat_str = "N/A (Offline)"

        print(
            f"{row['device_name']:<25} "
            f"{row['host']:<15} "
            f"{uptime_pct:>6.1f}%   "
            f"{row['total_checks']:<8} "
            f"{lat_str}"
        )

    if port_rows:
        print("\n[SERVICE & PORT AVAILABILITY SUMMARY]")
        print(f"{'Device Name':<25} {'Target':<20} {'Avail %':<10} {'Checks':<8} {'Avg Connect (ms)'}")
        print("-" * 78)

        for row in port_rows:
            avail_pct = round((row["open_count"] / row["total_checks"]) * 100, 1)
            target = f"{row['host']}:{row['port']}"
            lat_str = f"{row['avg_latency']} ms" if row["avg_latency"] is not None else "N/A"

            print(
                f"{row['device_name']:<25} "
                f"{target:<20} "
                f"{avail_pct:>6.1f}%   "
                f"{row['total_checks']:<8} "
                f"{lat_str}"
            )

    print("=" * 78 + "\n")


if __name__ == "__main__":
    generate_report()