import subprocess
import socket
import time
import re
from datetime import datetime


def check_ping(host: str, timeout_ms: int = 1000) -> dict:
    """
    Sends a single ICMP Echo Request using the OS ping utility (Windows).
    Returns reachability status and round-trip latency in milliseconds.
    """
    command = ["ping", "-n", "1", "-w", str(timeout_ms), host]
    
    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        output = result.stdout

        # Windows ping returns 0 if a reply was received, though we also verify 'TTL='
        # because 'Destination host unreachable' can sometimes return exit code 0.
        if result.returncode == 0 and "TTL=" in output.upper():
            # Match 'time=12ms' or 'time<1ms'
            match = re.search(r"time[=<](\d+)\s*ms", output, re.IGNORECASE)
            latency = float(match.group(1)) if match else 0.0
            return {
                "host": host,
                "status": "UP",
                "latency_ms": latency
            }
        else:
            return {
                "host": host,
                "status": "DOWN",
                "latency_ms": None
            }
    except Exception as e:
        return {
            "host": host,
            "status": "ERROR",
            "latency_ms": None,
            "error": str(e)
        }


def check_port(host: str, port: int, timeout_sec: float = 2.0) -> dict:
    """
    Attempts a TCP 3-way handshake on a specific host and port.
    Returns port status (OPEN/CLOSED) and connection time in milliseconds.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout_sec)
    
    start_time = time.perf_counter()
    try:
        result_code = sock.connect_ex((host, port))
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        
        if result_code == 0:
            return {
                "host": host,
                "port": port,
                "status": "OPEN",
                "latency_ms": elapsed_ms
            }
        else:
            return {
                "host": host,
                "port": port,
                "status": "CLOSED",
                "latency_ms": None
            }
    except socket.gaierror:
        return {
            "host": host,
            "port": port,
            "status": "DNS_ERROR",
            "latency_ms": None
        }
    except Exception as e:
        return {
            "host": host,
            "port": port,
            "status": "ERROR",
            "latency_ms": None,
            "error": str(e)
        }
    finally:
        sock.close()


if __name__ == "__main__":
    print(f"--- NetWatch Quick Diagnostic [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ---\n")
    
    # 1. Test ICMP Ping against public DNS and an unreachable IP
    test_hosts = ["1.1.1.1", "8.8.8.8", "192.0.2.1"]
    print("[ICMP Ping Checks]")
    for ip in test_hosts:
        res = check_ping(ip)
        lat = f"{res['latency_ms']} ms" if res['latency_ms'] is not None else "N/A"
        print(f"  Host: {res['host']:<15} | Status: {res['status']:<6} | Latency: {lat}")

    print("\n[TCP Port Checks]")
    # 2. Test TCP Ports (DNS over TCP on 1.1.1.1:53, HTTPS on google.com:443, closed port 81)
    test_services = [
        ("1.1.1.1", 53),
        ("google.com", 443),
        ("1.1.1.1", 81)
    ]
    for host, port in test_services:
        res = check_port(host, port)
        lat = f"{res['latency_ms']} ms" if res['latency_ms'] is not None else "N/A"
        print(f"  Target: {res['host']}:{res['port']:<7} | Status: {res['status']:<9} | Connect Time: {lat}")