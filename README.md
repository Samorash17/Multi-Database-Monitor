<!-- ====================================================================== -->
<!--                              HEADER BANNER                             -->
<!-- ====================================================================== -->

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:1e3a8a,50:2563eb,100:38bdf8&height=200&section=header&text=Multi-Database%20Monitor&fontSize=46&fontColor=ffffff&animation=fadeIn&fontAlignY=36&desc=One%20dashboard%20for%20SQL%20Server%20%E2%80%A2%20PostgreSQL%20%E2%80%A2%20Oracle%20%E2%80%A2%20MySQL&descAlignY=58&descSize=16" alt="Multi-Database Monitor banner" width="100%"/>

<a href="#-features">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=3000&pause=800&color=2563EB&center=true&vCenter=true&width=640&lines=Real-time+health+for+production+databases;Sessions+%E2%80%A2+Blocking+%E2%80%A2+Long-running+queries;Jobs+%E2%80%A2+Logs+%E2%80%A2+Storage+%E2%80%A2+Connections;Built+with+Python+%2B+Flask" alt="Typing SVG" />
</a>

<br/>

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-CC2927?style=for-the-badge&logo=microsoftsqlserver&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Oracle](https://img.shields.io/badge/Oracle-F80000?style=for-the-badge&logo=oracle&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white)

![Platform](https://img.shields.io/badge/platform-Windows-0078D6?style=flat-square&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-22c55e?style=flat-square)
![Status](https://img.shields.io/badge/status-active-success?style=flat-square)
![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen?style=flat-square)

**A lightweight, self-hosted web dashboard that gives DBAs and on-call engineers a single pane of glass<br/>over a mixed fleet of SQL Server, PostgreSQL, Oracle and MySQL instances.**

[Features](#-features) •
[Screenshots](#-screenshots) •
[Architecture](#-architecture) •
[Getting Started](#-getting-started) •
[Configuration](#%EF%B8%8F-configuration) •
[Roadmap](#%EF%B8%8F-roadmap)

</div>

---

## 📖 Table of Contents

- [About the Project](#-about-the-project)
- [Features](#-features)
- [Screenshots](#-screenshots)
- [Tech Stack](#%EF%B8%8F-tech-stack)
- [Architecture](#-architecture)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Running the App](#running-the-app)
- [Configuration](#%EF%B8%8F-configuration)
- [Project Structure](#-project-structure)
- [Routes & API](#-routes--api)
- [Security](#-security)
- [Roadmap](#%EF%B8%8F-roadmap)
- [Contributing](#-contributing)
- [License](#-license)
- [Author](#-author)

---

## 💡 About the Project

Production environments rarely run on a single database engine. Checking the health of each server usually means
jumping between **SSMS**, **pgAdmin**, **SQL Developer** and a handful of saved scripts — slow when something is on fire.

**Multi-Database Monitor** puts all of that behind one login:

- 🟢 A **fleet overview** shows every server as **ONLINE / OFFLINE** with version, CPU, memory and uptime.
- 🔍 Click any server to drill into **sessions, blocking chains, long-running queries, jobs, logs, storage and connections**.
- ⚡ Status probes run **in parallel** and are **cached** so the dashboard stays fast even when a host is unreachable.
- 🧩 Adding a new server is a **single entry** in a config file — no code changes.

> Built for a real production database team to cut the time from *"something's slow"* to *"here's the blocking query"*.

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🖥️ Fleet Dashboard
- Live **ONLINE / OFFLINE** status for every server
- Engine, edition and version at a glance
- **CPU %, memory %, uptime** per host
- Parallel health checks with smart caching<br/>(online 45 s · offline 15 s)
- One-click **refresh** that bypasses the cache

</td>
<td width="50%" valign="top">

### 🔎 Server Drill-down
- Active sessions
- Long-running queries (>10 min, optional >1 hr view)
- Blocking sessions & lock chains
- Failed / running agent jobs
- Error logs, database size, connection counts

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🔐 Authentication
- Sign-in validated against **Active Directory**
- Session-based access, every route protected
- Domain allow-list; blocks service / external accounts
- Credentials never rendered to the browser

</td>
<td width="50%" valign="top">

### 🛠️ Resilient Connectivity
- Windows **Trusted Connection** for SQL Server
- Automatic retries: short name → FQDN → port 1433
- **MultiSubnetFailover** for Always On listeners
- Friendly, sanitised error messages (no secrets leaked)

</td>
</tr>
</table>

### 📊 Metrics by Engine

| Metric | SQL Server | PostgreSQL | Oracle | MySQL |
|---|:---:|:---:|:---:|:---:|
| Active sessions | ✅ | ✅ | ✅ | ✅ |
| Long-running queries | ✅ | ✅ | ✅ | ✅ |
| Blocking sessions | ✅ | ✅ | ✅ | ✅ |
| Database size | ✅ | ✅ | ✅ | ✅ |
| Connection count | ✅ | ✅ | ✅ | ✅ |
| Failed jobs | ✅ | — | ✅ | — |
| Running jobs | ✅ | — | ✅ | — |
| Error / server logs | ✅ | — | ✅ | ✅ |
| Table bloat | — | ✅ | — | — |
| Autovacuum activity | — | ✅ | — | — |
| CPU / memory / uptime | ✅ | ✅ | ✅ | ✅ |

---

## 📸 Screenshots

> Add your own screenshots to [`docs/screenshots/`](docs/screenshots/) using the file names below.
> **Blur or mask real hostnames, logins and query text before committing.**

<div align="center">

| Login | Fleet Dashboard |
|:---:|:---:|
| <img src="docs/screenshots/login.png" alt="Login page" width="420"/> | <img src="docs/screenshots/dashboard.png" alt="Fleet dashboard" width="420"/> |

| Server Detail | Metric Table |
|:---:|:---:|
| <img src="docs/screenshots/server-detail.png" alt="Server detail" width="420"/> | <img src="docs/screenshots/metric-table.png" alt="Metric table" width="420"/> |

</div>

---

## 🛠️ Tech Stack

<div align="center">

| Layer | Technology |
|---|---|
| **Backend** | ![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) ![Flask](https://img.shields.io/badge/-Flask-000000?logo=flask&logoColor=white) ![Jinja](https://img.shields.io/badge/-Jinja2-B41717?logo=jinja&logoColor=white) |
| **Frontend** | ![HTML5](https://img.shields.io/badge/-HTML5-E34F26?logo=html5&logoColor=white) ![CSS3](https://img.shields.io/badge/-CSS3-1572B6?logo=css3&logoColor=white) ![JavaScript](https://img.shields.io/badge/-JavaScript-F7DF1E?logo=javascript&logoColor=black) |
| **Drivers** | `pyodbc` · `psycopg2` · `oracledb` · `PyMySQL` |
| **Auth** | Active Directory via Win32 `LogonUserW` (`ctypes`) |
| **Config** | `python-dotenv` · `.env` |
| **Concurrency** | `ThreadPoolExecutor` + thread-safe TTL cache |

</div>

---

## 🏗 Architecture

```mermaid
flowchart LR
    U([👤 User / Browser]) -->|HTTPS| F

    subgraph F[Flask App]
        direction TB
        A[🔐 Auth<br/>Active Directory] --> R[Blueprints<br/>dashboard · sql · pg · oracle · mysql]
        R --> S[Service Layer<br/>queries per engine]
        S --> C[(⏱ Status Cache<br/>TTL 15–45 s)]
        S --> P[Connection Manager<br/>retries · timeouts · failover]
    end

    P -->|ODBC · Trusted Conn| MS[(SQL Server)]
    P -->|psycopg2 · SSL| PG[(PostgreSQL)]
    P -->|oracledb| OR[(Oracle)]
    P -->|PyMySQL| MY[(MySQL)]

    classDef db fill:#1e3a8a,stroke:#38bdf8,color:#fff;
    class MS,PG,OR,MY db;
```

**Request flow for the fleet dashboard**

```mermaid
sequenceDiagram
    participant B as Browser
    participant D as /api/dashboard/status
    participant C as Status Cache
    participant DB as Database Servers

    B->>D: GET status (all servers)
    D->>C: cached result?
    alt cache hit
        C-->>D: ONLINE / OFFLINE
    else cache miss
        D->>DB: parallel probes (ThreadPool, ≤16 workers)
        DB-->>D: version · CPU · memory · uptime
        D->>C: store (45 s online / 15 s offline)
    end
    D-->>B: JSON → cards update live
```

---

## 🚀 Getting Started

### Prerequisites

| Requirement | Notes |
|---|---|
| **Windows** host | Needed for SQL Server Trusted Connection and AD sign-in |
| **Python 3.11+** | [python.org/downloads](https://www.python.org/downloads/) |
| **ODBC Driver 17 for SQL Server** | [Microsoft download](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) |
| Network access | To each monitored database host / port |
| A monitoring account | Read-only login on PostgreSQL / Oracle / MySQL |

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/Samorash17/sql_server_dashboard.git
cd sql_server_dashboard

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your environment file
copy .env.example .env
```

### Running the App

```bash
python run.py
```

Then open **http://localhost** in your browser and sign in.

> [!TIP]
> Start the process **as the Windows account** that has SQL Server access — the app prints a warning at
> startup if the current identity doesn't match `MSSQL_WINDOWS_USER`.

> [!NOTE]
> `run.py` starts Flask's development server on port 80 with `debug=True`. For production, serve the app
> with a WSGI server such as **Waitress** behind IIS or a reverse proxy, and turn debug off.

---

## ⚙️ Configuration

### 1. Environment variables (`.env`)

All secrets live in `.env`, which is **git-ignored**. Copy [`.env.example`](.env.example) and fill in your values:

| Variable | Description | Example |
|---|---|---|
| `APP_NAME` | Name shown in the header and login page | `Database Monitor` |
| `ALLOWED_DOMAIN` | Email domain allowed to sign in | `example.com` |
| `FLASK_SECRET_KEY` | Signs session cookies | `python -c "import secrets; print(secrets.token_hex(32))"` |
| `MONITOR_DB_USER` | Default monitoring login | `monitor_user` |
| `MSSQL_WINDOWS_USER` | Windows account for SQL Server | `DOMAIN\username` |
| `MSSQL_DNS_SUFFIX` | Suffix for remote SQL hosts | `example.local` |
| `PG_USER` / `PG_PASSWORD` | PostgreSQL credentials | — |
| `PG_HOST_1`, `PG_HOST_2` | PostgreSQL hosts | `pg-server-01.postgres.database.azure.com` |
| `ORACLE_USER` / `ORACLE_PASSWORD` | Oracle credentials | — |
| `ORACLE_HOST` / `ORACLE_SERVICE_NAME` | Oracle host and service | `oracle-host01.example.local` / `ORCLPDB1` |
| `MYSQL_HOST` … `MYSQL_PASSWORD` | Optional MySQL server | Leave `MYSQL_HOST` empty to disable |
| `SQL_CONNECT_TIMEOUT` | Connect timeout (s) | `15` |
| `STATUS_CONNECT_TIMEOUT` | Dashboard probe timeout (s) | `10` |

### 2. Server inventory (`app/settings.py`)

Each monitored server is a single entry:

```python
SQL_SERVERS = [
    _sql_server(
        "MSSQL-PROD-01",           # display name in the dashboard
        "sqlhost01",               # host / instance the driver connects to
        custom_long_queries=True,  # adds the "> 1 hr" long-query page
    ),
    _sql_server(
        "MSSQL-PROD-02",
        "sql-ag-listener01",
        multi_subnet_failover=True,  # Always On availability group listener
    ),
]
```

<details>
<summary><b>📋 All SQL Server options</b></summary>

| Option | Purpose |
|---|---|
| `custom_long_queries=True` | Enables the *Long Running Queries (> 1 hr)* page |
| `multi_subnet_failover=True` | Adds `MultiSubnetFailover=yes` for AG listeners |
| `port=1433` | Connect on an explicit port |
| `try_default_port=True` | Retry on 1433 if the first attempt fails |
| `encrypt_fallback=True` | Retry with `Encrypt=no` for older servers |
| `remote=True` | Try the FQDN first (uses `MSSQL_DNS_SUFFIX`) |

</details>

### 3. Branding & sign-in domain

Set `APP_NAME` (shown in the header and login page) and `ALLOWED_DOMAIN` (e.g. `example.com`) in `.env`.
Only users with an `@ALLOWED_DOMAIN` email can sign in.

---

## 📁 Project Structure

```text
sql_server_dashboard/
├── app/
│   ├── __init__.py            # App factory, login guard, blueprint registration
│   ├── settings.py            # Server inventory + env loading
│   ├── users.py               # Active Directory authentication
│   ├── routes/                # Flask blueprints
│   │   ├── auth.py            #   /login, /logout
│   │   ├── dashboard.py       #   fleet view, status API, server detail
│   │   ├── sqlserver.py       #   /server/sql/...
│   │   ├── postgres.py        #   /server/postgres/...
│   │   ├── oracle.py          #   /server/oracle/...
│   │   └── mysql.py           #   /server/mysql/...
│   ├── services/              # Engine-specific query logic
│   │   ├── connections.py     #   drivers, retries, timeouts
│   │   ├── status_cache.py    #   thread-safe TTL cache
│   │   ├── host.py            #   CPU / memory / uptime
│   │   ├── errors.py          #   sanitised, user-friendly errors
│   │   └── sqlserver.py · postgres.py · oracle.py · mysql.py
│   └── vendor/pymysql/        # Vendored MySQL driver
├── static/                    # CSS + vanilla JS
├── templates/                 # Jinja2 pages
├── docs/screenshots/          # README images
├── .env.example               # Template for secrets
├── requirements.txt
└── run.py                     # Entry point
```

---

## 🔌 Routes & API

<details>
<summary><b>Click to expand</b></summary>

| Method | Route | Description |
|---|---|---|
| `GET/POST` | `/login` | Sign-in page |
| `GET` | `/logout` | End session |
| `GET` | `/` · `/dashboard` | Fleet overview |
| `GET` | `/api/dashboard/status?name=&refresh=1` | JSON health status (one or all servers) |
| `GET` | `/server/<name>` | Server detail page |
| `GET` | `/server/sql/<name>/{sessions, long_queries, custom_long_queries, blocking, running_jobs, failed_jobs, sql_logs, database_size, connection_count}` | SQL Server metrics |
| `GET` | `/server/postgres/<name>/{sessions, long_queries, blocking, bloat, autovacuum, database_size, connection_count}` | PostgreSQL metrics |
| `GET` | `/server/oracle/<name>/{sessions, long_queries, blocking, running_jobs, failed_jobs, ora_errors, database_size, connection_count}` | Oracle metrics |
| `GET` | `/server/mysql/<name>/{sessions, long_queries, blocking, errors, database_size, connection_count}` | MySQL metrics |

</details>

---

## 🔒 Security

- 🔑 **No secrets in code**: every credential is read from `.env`, which is excluded by `.gitignore`.
- 🧹 **Sanitised errors**: connection strings and passwords are stripped from error messages before display.
- 🙈 **Secret fields hidden**: `username` / `password` are removed from server configs before rendering.
- 🚪 **Login required** on every route except `/login` and static assets.
- 🛡️ Monitoring accounts should be **read-only** (e.g. `VIEW SERVER STATE`, `pg_monitor`, `SELECT_CATALOG_ROLE`).

Found a vulnerability? Please open a private security advisory rather than a public issue.

---

## 🗺️ Roadmap

- [x] SQL Server, PostgreSQL and Oracle support
- [x] MySQL support
- [x] Parallel health probes with caching
- [x] Active Directory sign-in
- [ ] Historical metrics and trend charts
- [ ] Email / Teams alerts on OFFLINE or blocking
- [ ] Docker image and Linux support (SQL auth)
- [ ] Role-based access (read-only vs. admin)
- [ ] Unit tests and CI pipeline

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the project
2. Create your feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m "Add amazing feature"`
4. Push the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

---

## 📄 License

Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for details.

---

## 👤 Author

<div align="center">

**Samorash17**

[![GitHub](https://img.shields.io/badge/GitHub-Samorash17-181717?style=for-the-badge&logo=github)](https://github.com/Samorash17)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/your-profile)

⭐ **If you find this project useful, consider giving it a star!** ⭐

</div>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:38bdf8,50:2563eb,100:1e3a8a&height=120&section=footer" alt="footer" width="100%"/>
