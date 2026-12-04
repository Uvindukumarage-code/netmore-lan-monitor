import socket
import subprocess
import re
import ipaddress
from concurrent.futures import ThreadPoolExecutor, as_completed
from monitor import check_ping


def get_local_ip() -> str:
    """Finds the primary local LAN IPv4 address of this machine."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Does not actually send packets; just asks the OS which interface routes to the internet
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    finally:
        sock.close()


def get_arp_table() -> dict[str, str]:
    """Parses Windows 'arp -a' output to map IPv4 addresses to MAC addresses."""
    arp_map = {}
    try:
        output = subprocess.check_output(["arp", "-a"], text=True)
        # Matches lines like: 192.168.1.1          aa-bb-cc-dd-ee-ff     dynamic
        pattern = re.compile(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F]{2}(?:-[0-9a-fA-F]{2}){5})\s+dynamic")
        for line in output.splitlines():
            match = pattern.search(line)
            if match:
                ip, mac = match.groups()
                arp_map[ip] = mac.upper()
    except Exception:
        pass
    return arp_map


def resolve_hostname(ip: str) -> str:
    """Attempts reverse DNS lookup to get the device's hostname."""
    try:
        hostname, _, _ = socket.gethostbyaddr(ip)
        return hostname
    except Exception:
        return "Unknown"


def scan_local_network(subnet: str | None = None, max_workers: int = 50) -> list[dict]:
    """
    Discovers active devices on the local /24 subnet using concurrent ICMP pings
    combined with Windows ARP cache inspection.
    """
    local_ip = get_local_ip()
    if not subnet:
        network = ipaddress.IPv4Network(f"{local_ip}/24", strict=False)
    else:
        network = ipaddress.IPv4Network(subnet, strict=False)

    print(f"\nScanning local subnet {network} (Host IP: {local_ip})...")
    hosts = [str(ip) for ip in network.hosts()]

    ping_results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_ip = {executor.submit(check_ping, ip, 400): ip for ip in hosts}
        for future in as_completed(future_to_ip):
            res = future.result()
            if res["status"] == "UP":
                ping_results[res["host"]] = res["latency_ms"]

    # Read ARP table after the sweep to catch devices blocking ICMP + get MAC addresses
    arp_table = get_arp_table()
    discovered_ips = sorted(
        set(ping_results.keys()) | set(arp_table.keys()),
        key=lambda ip: ipaddress.IPv4Address(ip)
    )

    devices = []
    for ip in discovered_ips:
        # Filter ARP entries to only include IPs inside our target subnet
        if ipaddress.IPv4Address(ip) not in network:
            continue

        devices.append({
            "ip": ip,
            "mac": arp_table.get(ip, "Local Host" if ip == local_ip else "N/A"),
            "hostname": resolve_hostname(ip),
            "ping_status": "UP" if ip in ping_results else "ARP_ONLY (ICMP Blocked)",
            "latency_ms": ping_results.get(ip)
        })

    return devices


def print_discovery_table(devices: list[dict]) -> None:
    """Prints discovered LAN devices in a formatted table."""
    print("\n" + "=" * 86)
    print("                        NETMORE LOCAL NETWORK DISCOVERY")
    print("=" * 86)
    print(f"{'IP Address':<16} {'MAC Address':<19} {'Hostname':<24} {'Status':<24} {'Latency'}")
    print("-" * 86)

    for d in devices:
        lat = f"{d['latency_ms']} ms" if d["latency_ms"] is not None else "-"
        print(
            f"{d['ip']:<16} "
            f"{d['mac']:<19} "
            f"{d['hostname'][:23]:<24} "
            f"{d['ping_status']:<24} "
            f"{lat}"
        )

    print("=" * 86)
    print(f"Total active devices found: {len(devices)}\n")


if __name__ == "__main__":
    found = scan_local_network()
    print_discovery_table(found)