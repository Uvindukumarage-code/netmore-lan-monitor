import json
import time
import argparse
from datetime import datetime
from pathlib import Path

from monitor import check_ping, check_port
from database import init_db, log_ping_result, log_port_result
from reporter import generate_report
from discovery import scan_local_network, print_discovery_table
from dashboard import start_dashboard

TARGETS_FILE = "targets.json"


def load_targets(file_path: str = TARGETS_FILE) -> list[dict]:
    """Loads device targets and ports from targets.json."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file '{file_path}' not found.")
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("devices", [])


def save_discovered_targets(discovered: list[dict], file_path: str = TARGETS_FILE) -> None:
    """Adds newly discovered LAN devices to targets.json without duplicating existing hosts."""
    existing = load_targets(file_path)
    existing_hosts = {d["host"] for d in existing}

    added = 0
    for dev in discovered:
        if dev["ip"] not in existing_hosts:
            label = dev["hostname"] if dev["hostname"] != "Unknown" else f"LAN Device ({dev['ip']})"
            existing.append({
                "name": label,
                "host": dev["ip"],
                "ports": [80, 443]
            })
            added += 1

    with Path(file_path).open("w", encoding="utf-8") as f:
        json.dump({"devices": existing}, f, indent=2)

    print(f"Added {added} new device(s) to '{file_path}'.")


def run_monitoring_cycle(devices: list[dict]) -> None:
    """Executes one full ICMP ping and TCP port sweep across all configured devices."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[{timestamp}] Running NetMore Diagnostic Sweep...")

    for device in devices:
        name = device["name"]
        host = device["host"]
        ports = device.get("ports", [])

        ping_res = check_ping(host)
        log_ping_result(name, host, ping_res["status"], ping_res["latency_ms"])

        lat_display = f"{ping_res['latency_ms']} ms" if ping_res["latency_ms"] is not None else "N/A"
        print(f"  [PING] {name:<24} ({host:<13}) -> {ping_res['status']:<5} | Latency: {lat_display}")

        for port in ports:
            port_res = check_port(host, port)
            log_port_result(name, host, port, port_res["status"], port_res["latency_ms"])

            p_lat = f"{port_res['latency_ms']} ms" if port_res["latency_ms"] is not None else "N/A"
            print(f"    └── [PORT {port:<5}] Status: {port_res['status']:<9} | Connect: {p_lat}")


def main() -> None:
    parser = argparse.ArgumentParser(description="NetMore - Network Monitoring & Diagnostics System")
    parser.add_argument("--discover", action="store_true", help="Scan local LAN to discover active devices")
    parser.add_argument("--save", action="store_true", help="Save discovered devices into targets.json")
    parser.add_argument("--loop", action="store_true", help="Run continuously on a fixed interval")
    parser.add_argument("--interval", type=int, default=30, help="Seconds between checks in loop mode (default: 30)")
    parser.add_argument("--report", action="store_true", help="Display historical uptime and latency report")
    parser.add_argument("--dashboard", action="store_true", help="Launch local web dashboard on port 8080")
    args = parser.parse_args()

    init_db()

    if args.dashboard:
        start_dashboard()
        return

    if args.discover:
        found_devices = scan_local_network()
        print_discovery_table(found_devices)
        if args.save:
            save_discovered_targets(found_devices)
        return

    if args.report:
        generate_report()
        return

    devices = load_targets()
    if not devices:
        print("No devices configured in targets.json.")
        return

    if args.loop:
        print(f"Starting continuous monitoring every {args.interval} seconds. Press Ctrl+C to stop.")
        try:
            while True:
                run_monitoring_cycle(devices)
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nMonitoring stopped by user. Generating summary report...")
            generate_report()
    else:
        run_monitoring_cycle(devices)
        print("\nSweep complete. Run 'python main.py --report' to view aggregated metrics.")


if __name__ == "__main__":
    main()