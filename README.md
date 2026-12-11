<div align="center">
  <img src="netmore_logo.jpg" alt="NetMore Logo" width="120" />
</div>

# NetMore - Zero-Dependency Network Monitoring & LAN Diagnostics System

![Python](https://img.shields.io/badge/Python-3.10%2B%20Standard%20Library-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/Storage-SQLite3-003B57?logo=sqlite&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Cross--Platform-0078D6?logo=windows&logoColor=white)

A lightweight, portable network monitoring, TCP service probing, and local subnet discovery system built strictly with **Python's standard library**, **SQLite**, and a custom **NOC-style web telemetry dashboard**.

---

## Project Overview

NetMore provides a centralized CLI and browser-based telemetry dashboard for monitoring live network endpoints and discovering active devices on a local area network (LAN).

It tracks ICMP reachability, round-trip latency (RTT), TCP port availability, and historical uptime percentages while persisting every diagnostic check into a local SQLite database.

Unlike heavy enterprise suites that require third-party drivers or external dependencies, NetMore runs natively out of the box using zero external `pip` packages.

---

## Key Features

- **Telemetry Overview:** Displays active hosts online, historical fleet availability percentage, mean round-trip response time, and open TCP services.
- **Host Reachability & Latency Tracking:** Measures ICMP echo reachability alongside average, minimum, and maximum latency (ms) with visual uptime SLA progress bars.
- **TCP Service & Port Probes:** Verifies Layer 4 TCP 3-way handshakes and connection response times across critical ports (DNS, HTTP, HTTPS, SSH).
- **Concurrent LAN Discovery:** Scans the local `/24` subnet in seconds using multithreaded ICMP sweeps combined with Layer 2 ARP cache inspection (`arp -a`) and reverse DNS lookups to detect stealthy devices that block ping requests.
- **Historical SQLite Logging:** Persists all ICMP ping and TCP port results into `netmore.db` for historical SLA aggregation and live audit trails.
- **NOC Web Dashboard & CLI Reports:** Serves an interactive dark-mode dashboard on `127.0.0.1:8080` with live SVG latency sparklines, search/status filters, and on-demand scan triggers, plus formatted terminal reports.

---

## Dashboard Preview

<!-- Take a screenshot of http://127.0.0.1:8080, save it as screenshots/dashboard.png, and commit it to render here -->

![NetMore Dashboard](screenshots/dashboard.png)

---

## Architecture & Diagnostic Workflow

The system separates network probing, LAN discovery, SQLite persistence, CLI reporting, and the HTTP JSON telemetry server into modular Python components.

```text
                 User / Scheduler
                        |
          +-------------+-------------+
          |                           |
          v                           v
    CLI Entrypoint             Web Dashboard UI
      (main.py)                  (index.html)
          |                           |
          |                     HTTP /api/*
          |                           |
          v                           v
   +-------------------------------------+
   |        Core Diagnostic Engine       |
   |  - ICMP & TCP Probes (monitor.py)   |
   |  - Subnet & ARP Scan (discovery.py) |
   +-------------------------------------+
          |                           |
          v                           v
   SQLite Telemetry DB         CLI Report Engine
     (database.py)               (reporter.py)
```

### Diagnostic & Telemetry Stages

**1. Configuration & Target Loading**

`main.py` reads monitored hosts, labels, and target TCP ports from `targets.json`. Newly discovered LAN devices can also be automatically appended using `--discover --save`.

**2. Layer 3 & Layer 4 Health Sweeps**

`monitor.py` executes ICMP echo checks and non-blocking TCP socket connections (`socket.create_connection`), recording status (`UP`/`DOWN`, `OPEN`/`CLOSED`) and millisecond response times.

**3. Multithreaded LAN Subnet Discovery**

`discovery.py` auto-detects the host's local IPv4 subnet and runs a 50-worker `ThreadPoolExecutor` ping sweep followed by `arp -a` parsing to resolve physical MAC addresses and hostnames.

**4. SQLite Persistence & Reporting**

`database.py` stores timestamped records in `netmore.db`, which `reporter.py` and `dashboard.py` query to calculate uptime SLAs, latency distributions, and recent audit logs.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3 (Standard Library) | Core probing engine, multithreading, CLI, and HTTP server |
| SQLite3 | Local relational storage for ping and port telemetry history |
| JSON | Human-readable target device and port configuration (`targets.json`) |
| HTML5 | Semantic dashboard structure (`index.html`) |
| CSS3 (Oswald & Inter) | Dark-mode NOC styling, progress bars, and responsive grid layout |
| JavaScript (Fetch API) | Asynchronous telemetry polling, filtering, and on-demand scans |
| SVG | Lightweight vector latency trendline rendering without external libraries |

---

## Project Structure

```text
netmore/
├── main.py           # CLI orchestrator (--discover, --save, --loop, --report, --dashboard)
├── monitor.py        # ICMP ping and TCP socket health check functions
├── discovery.py      # Concurrent subnet scanner, ARP table parser, and reverse DNS
├── database.py       # SQLite schema initialization and telemetry logging
├── reporter.py       # Terminal uptime and latency summary report generator
├── dashboard.py      # Built-in ThreadingHTTPServer, static asset server, and /api/* endpoints
├── index.html        # NOC-style dark-mode frontend dashboard
├── targets.json      # Monitored hosts and TCP port definitions
├── netmore_logo.jpg  # Project branding asset
├── .gitignore        # Excludes __pycache__/ and local *.db files
└── README.md         # Project documentation
```

---

## Installation & Local Setup

### Prerequisites

- Python 3.10 or higher
- Git

### 1. Clone the Repository

```bash
git clone [https://github.com/UvinduKumarage-code/netmore-network-monitoring-and-lan-diagnostics-system.git](https://github.com/UvinduKumarage-code/netmore-network-monitoring-and-lan-diagnostics-system.git)

cd netmore
```

### 2. Discover Local Network Devices (Optional)

Scan your local Wi-Fi/LAN subnet and save active devices into `targets.json`:

```bash
python main.py --discover --save
```

### 3. Run a Single Diagnostic Sweep

```bash
python main.py
```

### 4. Launch the Web Telemetry Dashboard

```bash
python main.py --dashboard
```

Open your browser and navigate to:

http://127.0.0.1:8080

### 5. View Historical CLI Report

```bash
python main.py --report
```

### 6. Run Continuous Monitoring Mode

```bash
python main.py --loop --interval 30
```

---

## Local API Endpoints

When the dashboard server (`dashboard.py`) is active on `127.0.0.1:8080`, it exposes three local JSON endpoints:

- `GET /api/metrics` — Returns aggregated host reachability, TCP port availability, and the 25 most recent telemetry logs.
- `GET /api/discover` — Triggers a live Layer 3 ICMP + Layer 2 ARP scan of the local `/24` subnet and returns discovered IP/MAC mappings.
- `POST /api/scan` — Executes an immediate diagnostic sweep across all targets in `targets.json` and writes results to `netmore.db`.

---

## Current Limitations

- Designed primarily for Windows `ping` and `arp -a` output formats; Linux/macOS flag adjustments are required for full cross-OS parity.
- Binds strictly to `127.0.0.1` (localhost) without authentication headers, as it is intended for local diagnostic use rather than public internet exposure.
- Uses ICMP echo and TCP connect probes rather than raw packet sniffing or SNMP polling.

---

## Future Improvements

- Add cross-platform OS detection in `monitor.py` and `discovery.py` for native Linux and macOS execution.
- Add MAC address OUI vendor lookup to identify device manufacturers (e.g., Apple, Samsung, TP-Link) during LAN discovery.
- Implement threshold-based alerting (desktop notifications or webhook alerts when a host goes offline or latency spikes).
- Add CSV/JSON telemetry export directly from the web dashboard.
- Package the application with a `Dockerfile` for containerized deployment.

---

## Author

**Uvindu Kumarage**

Software Engineering Undergraduate

GitHub: [@UvinduKumarage-code](https://github.com/UvinduKumarage-code)

---

*NetMore is a systems and networking portfolio project focused on pure-Python socket programming, concurrent network discovery, and telemetry visualization.*
