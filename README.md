<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0B1026,50:2563EB,100:7C3AED&height=230&section=header&text=TRUSTLEAD%20AI&fontSize=58&fontColor=ffffff&animation=fadeIn&fontAlignY=36&desc=B2B%20Lead%20Intelligence%2C%20Data%20Quality%20%26%20Privacy%20Platform&descSize=18&descAlignY=58" alt="TRUSTLEAD AI banner" width="100%"/>

<a href="https://trust-lead-ai.vercel.app"><img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&duration=2800&pause=900&color=22D3EE&center=true&vCenter=true&width=720&height=50&lines=Lead+Intelligence;Evidence+Verification;Revenue+Prioritization;Privacy+Intelligence;Outreach+Protection" alt="Lead Intelligence, Evidence Verification, Revenue Prioritization, Privacy Intelligence, Outreach Protection"/></a>

### *Turn fragmented business data into trusted, actionable revenue intelligence.*

<br/>

<a href="https://trust-lead-ai.vercel.app"><img src="https://img.shields.io/badge/%F0%9F%9A%80%20LIVE%20APPLICATION-Open%20the%20App-2563EB?style=for-the-badge&labelColor=0B1026" alt="Live application"/></a>
<a href="https://trustlead-ai-backend.onrender.com/docs"><img src="https://img.shields.io/badge/API%20DOCS-Swagger%20UI-06B6D4?style=for-the-badge&labelColor=0B1026" alt="Interactive API documentation"/></a>
<a href="https://trustlead-ai-backend.onrender.com/health"><img src="https://img.shields.io/badge/BACKEND-Health%20Check-7C3AED?style=for-the-badge&labelColor=0B1026" alt="Backend health"/></a>
<a href="https://github.com/sakshiii132/TrustLead-AI"><img src="https://img.shields.io/badge/SOURCE-GitHub-181717?style=for-the-badge&logo=github&labelColor=0B1026" alt="GitHub repository"/></a>

<br/><br/>

<img src="https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=white&labelColor=0B1026" alt="React"/>
<img src="https://img.shields.io/badge/Vite-8-646CFF?style=flat-square&logo=vite&logoColor=white&labelColor=0B1026" alt="Vite"/>
<img src="https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white&labelColor=0B1026" alt="Python"/>
<img src="https://img.shields.io/badge/FastAPI-REST%20API-009688?style=flat-square&logo=fastapi&logoColor=white&labelColor=0B1026" alt="FastAPI"/>
<img src="https://img.shields.io/badge/PostgreSQL-Neon-4169E1?style=flat-square&logo=postgresql&logoColor=white&labelColor=0B1026" alt="PostgreSQL on Neon"/>
<img src="https://img.shields.io/badge/SQLite-local%20dev-003B57?style=flat-square&logo=sqlite&logoColor=white&labelColor=0B1026" alt="SQLite"/>
<img src="https://img.shields.io/badge/Vercel-frontend-000000?style=flat-square&logo=vercel&logoColor=white&labelColor=0B1026" alt="Vercel"/>
<img src="https://img.shields.io/badge/Render-backend-46E3B7?style=flat-square&logo=render&logoColor=white&labelColor=0B1026" alt="Render"/>
<img src="https://img.shields.io/badge/Pytest-66%20tests-0A9EDC?style=flat-square&logo=pytest&logoColor=white&labelColor=0B1026" alt="Pytest"/>
<img src="https://img.shields.io/badge/GitHub%20Actions-CI-2088FF?style=flat-square&logo=githubactions&logoColor=white&labelColor=0B1026" alt="GitHub Actions"/>

</div>

<br/>

> **TRUSTLEAD AI** helps sales and business development teams find valuable prospects, validate company information, prioritize revenue opportunities, verify evidence, maintain data quality and protect outreach workflows.
> It is **not a scraper and not a chatbot wrapper**. It is a lead *reliability* platform that turns fragmented information into structured, explainable and evidence-backed sales intelligence.

---

## 📑 Contents

[The problem](#problem) · [Caprae challenge](#challenge) · [Differentiators](#differentiators) · [Modules](#modules) · [Architecture](#architecture) · [Engineering](#engineering) · [Security](#security) · [Screenshots](#screenshots) · [Setup](#setup) · [Testing](#testing) · [Roadmap](#roadmap) · [Author](#author)

---

<a id="problem"></a>

## 🎯 The Business Problem

Sales teams rarely struggle to *find* companies. They struggle to **trust** what they find.

| Pain point | What it costs |
|---|---|
| Fragmented company information across sources | Hours of manual cross-checking |
| Inaccurate or outdated lead records | Wasted outreach and lost credibility |
| Duplicate prospects | The same company contacted twice |
| Unverified revenue and employee information | Poor qualification decisions |
| Conflicting facts across sources | No clear answer on which value is right |
| Weak lead prioritization | Time spent on low-quality prospects |
| Privacy and outreach compliance risk | Contacting people who should be left alone |

**Scraping alone does not solve this.** More raw records only means more noise. TRUSTLEAD AI adds the missing layers: *verification, prioritization, privacy awareness and outreach discipline.*

---

<a id="challenge"></a>

## 🏆 Built for the Caprae Capital Better Lead Generation Tool Challenge

**Challenge objective:** study the lead generation business model, identify high-impact opportunities, and build meaningful improvements to a lead generation tool.

**The product decisions I made:**

| Instead of... | I focused on... |
|---|---|
| Scraping as much data as possible | **Lead reliability** |
| Showing raw company records | **Explainable lead prioritization** |
| Trusting every extracted data point | **Evidence verification and conflict detection** |
| Treating outreach as an unrestricted action | **Suppression and privacy-aware screening** |
| A disconnected demo | **A full-stack application with cloud deployment and persistent database support** |

<details>
<summary><b>Challenge scope vs. later engineering (click to expand)</b></summary>

<br/>

- **Challenge phase:** product research, identifying the high-impact opportunity (lead trust), and building the core product concept and first working implementation.
- **Subsequent engineering:** dashboards and intelligence upgrades, automated tests, a CI pipeline, PostgreSQL production support on Neon with a migration tool, cloud deployment on Vercel and Render, and SSRF-safe website scanning.

The production platform described below is the result of continued engineering after the challenge starting point, and is documented as such.

</details>

---

<a id="differentiators"></a>

## ✨ The Three Product Differentiators

### 🔍 Lead Truth Engine
*Make company intelligence more trustworthy.*

- Evidence collection with a saved history per company and field
- Company claim verification
- **Source reliability assessment** by source type (for example official website vs. third-party directory)
- **Information freshness assessment** based on when evidence was checked
- Conflicting information detection across sources
- Evidence strength and confidence assessment
- Conflict resolution with reviewer, reason and timestamp history
- JSON and CSV exports

> **Business value:** decisions are based on verified, explainable company information instead of blindly trusting scraped records.

### 📈 Revenue Opportunity Prioritizer
*Show which prospects deserve attention first.*

- **Explainable lead scoring (0–100)** with a visible breakdown:

| Signal | Weight |
|---|---|
| Industry match | 30 |
| Employee size | 25 |
| Revenue fit | 20 |
| Geography | 15 |
| Data completeness | 10 |

- Leads classified as **High**, **Medium** or **Low**
- Data quality indicators: missing values, duplicate companies, invalid emails, completeness
- Duplicate company detection

> **Business value:** less time reviewing irrelevant prospects, more time on the opportunities most likely to matter.

### 🛡️ Outreach Intelligence Guard
*Reduce outreach risk and improve contact discipline.*

- Suppression list management for **email, phone and company** identifiers
- Normalized identifier matching
- Outreach eligibility checks before contact
- **Suppression enforcement** when recording outreach
- Outreach history and previous-outreach checks

> **Business value:** teams avoid contacting suppressed entities and keep a clean, auditable outreach record.

---

<a id="modules"></a>

## 🧩 Product Modules

| Module | What it does |
|---|---|
| 📊 **Overview Dashboard** | Live metrics: total leads, analyzed companies, evidence records, active suppressions and data quality of the latest dataset |
| 🎯 **Lead Intelligence** | Upload CSV or XLSX lead files (up to 10 MB), analyze data quality and rank leads with explainable scores |
| 🔎 **Evidence Intelligence** | Verify company claims, assess source reliability and freshness, detect conflicts, resolve them, view history and export |
| 🚫 **Outreach Risk** | Manage suppression records, screen contacts and enforce suppression before outreach |
| 🌐 **Website Intelligence** | Scan public company websites and extract structured information safely (see [Security](#security)) |
| 🔒 **Privacy Intelligence** | Detect and mask email addresses and phone numbers in datasets |

<details>
<summary><b>What Website Intelligence extracts</b></summary>

<br/>

Public page title, meta description, headings, email addresses, phone numbers, social profiles, a page text excerpt, the source URL and an extraction timestamp. Extracted data is labeled **unverified** until it passes through evidence verification. The scanner can follow a limited number of same-site internal pages (for example about, contact, products) while respecting `robots.txt`.

</details>

---

<a id="architecture"></a>

## 🏗️ Technical Architecture

```mermaid
flowchart TD
    U(["👤 Sales / BD user"]) --> FE["⚛️ React + Vite frontend<br/>hosted on Vercel"]
    FE -->|"REST / JSON"| API["⚡ FastAPI REST backend<br/>hosted on Render"]

    subgraph SVC["Core intelligence services"]
        LS["Lead scoring"]
        DQ["Data quality"]
        EV["Evidence verification"]
        PI["Privacy intelligence"]
        WI["Website intelligence"]
        SP["Outreach suppression"]
    end

    API --> SVC
    SVC -->|"persist datasets, evidence, suppressions"| DB[("🗄️ Neon PostgreSQL")]
    WI -->|"validated public HTTP(S) only"| WEB(["🌐 Public company websites"])
```

```mermaid
sequenceDiagram
    participant U as User
    participant F as React frontend (Vercel)
    participant A as FastAPI backend (Render)
    participant D as Neon PostgreSQL
    U->>F: Upload lead file (CSV / XLSX)
    F->>A: POST /api/upload
    A->>D: Store dataset and records
    A-->>F: Dataset ID and preview
    F->>A: POST /api/evidence/dataset/:id/analyze
    A->>D: Save evidence and read history
    A-->>F: Claims, conflicts, strength
    F->>A: POST /api/suppression/outreach/check
    A->>D: Check suppression records
    A-->>F: Outreach eligibility
```

### Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 19, Vite, JavaScript, CSS, Lucide icons |
| **Backend** | Python, FastAPI, REST API, Pydantic, Pandas |
| **Database** | Neon PostgreSQL in production · SQLite for local development · Psycopg 3 |
| **Hosting** | Vercel (frontend) · Render (backend) · Neon (managed PostgreSQL) |
| **Quality** | Pytest · GitHub Actions CI (backend tests and frontend build) |

### API surface

<details>
<summary><b>Endpoints (full interactive docs: <a href="https://trustlead-ai-backend.onrender.com/docs">/docs</a>)</b></summary>

<br/>

| Area | Endpoints |
|---|---|
| Service | `GET /` · `GET /health` |
| Upload | `POST /api/upload` · `GET /api/datasets/{dataset_id}` |
| Analysis | `POST /api/analyze` |
| Scoring | `POST /api/scoring/analyze` |
| Privacy | `POST /api/privacy/analyze` |
| Evidence | `POST /api/evidence/analyze` · `POST /api/evidence/resolve` · `GET /api/evidence/history` · `GET /api/evidence/export/json` · `GET /api/evidence/export/csv` · `POST /api/evidence/dataset/{dataset_id}/analyze` |
| Suppression | `POST /api/suppression/add` · `GET /api/suppression/records` · `PATCH /api/suppression/records/{id}/deactivate` · `POST /api/suppression/check` · `POST /api/suppression/outreach` · `POST /api/suppression/outreach/check` |
| Website | `POST /api/website-intelligence/scan` |
| Dashboard | `GET /api/dashboard/metrics` |

</details>

### Deployment and database strategy

- The frontend is built with Vite and served by **Vercel**. It reads the API address from `VITE_API_BASE_URL`.
- The backend runs on **Render**. CORS allows the local dev server and the production Vercel origin.
- The backend selects its database at startup: when `DATABASE_URL` is set it connects to **PostgreSQL (Neon)** with Psycopg 3; otherwise it uses a local **SQLite** file. The same service code runs against both.
- Data is persistent: datasets, dataset records, evidence history, conflict resolutions, suppression records and outreach history all live in the database.

---

<a id="engineering"></a>

## 🛠️ Engineering Improvements & Technical Contributions

| Improvement | Why it matters |
|---|---|
| **SQLite-only → PostgreSQL production support** | Data survives restarts and redeploys, which a free-tier host cannot guarantee with a local file |
| **Database compatibility adapter** (`PostgresConnection`) | The existing SQLite-style service code keeps working unchanged on PostgreSQL, avoiding a risky rewrite |
| **SQL placeholder translation** | Converts `?` to `%s` while leaving quoted strings, comments and dollar-quoted text untouched, so queries are not corrupted |
| **PostgreSQL-compatible inserts and ID retrieval** | Uses `RETURNING` where PostgreSQL needs it, so new record IDs are returned correctly |
| **Bulk insertion compatibility** | `executemany` is adapted for PostgreSQL so batch evidence saves work in production |
| **SQLite → PostgreSQL migration tool** | `migrate_sqlite_to_postgres.py` moves six tables; it is read-only by default and writes only with `--apply` |
| **Persistent datasets and evidence history** | Analysis can be repeated, audited and exported over time |
| **Production CORS configuration** | The deployed frontend and backend can talk to each other while other origins stay blocked |
| **SSRF-safe public website scanning** | Lets users scan websites without letting the server be pointed at internal networks |
| **Public URL and redirect validation** | Every redirect hop is re-validated, not only the first URL |
| **Controlled website response sizes** | Prevents oversized pages from exhausting memory or time |
| **Privacy-aware processing** | Emails and phones can be masked before data is displayed or shared |
| **Automated backend tests and CI** | Changes are checked on every push and pull request |
| **Cloud deployment** | A real, reachable product rather than a local demo |

---

<a id="security"></a>

## 🔐 Security and Responsible Data Collection

| Protection | How it works in this codebase |
|---|---|
| **SSRF protection** | Only `http` and `https` URLs; `localhost` is rejected; the hostname is resolved and **every address must be a public (global) IP** |
| **IP pinning** | The scanner connects **only to the pre-approved public IPs**, so a hostname cannot switch to an internal address after validation |
| **Redirect validation** | At most **3 redirects**, each validated independently; subpage crawls may never redirect outside the original site |
| **Restricted response sizes** | **2 MB per page**, **8 MB per scan**, and a 512 KB limit for `robots.txt` |
| **Timeouts** | 5-second connection timeout and 10-second read timeout |
| **Controlled scanning** | A limited crawl of up to 8 same-site pages, a polite crawl-delay cap, and a clear `TRUSTLEAD-AI` user agent |
| **`robots.txt` respected** | Pages disallowed by `robots.txt` are skipped; if `robots.txt` cannot be retrieved safely, internal crawling stops |
| **Upload limits** | CSV and XLSX only, maximum 10 MB |
| **PII masking** | Email addresses and phone numbers are detected and masked |
| **Suppression enforcement** | Outreach to a suppressed email, phone or company is blocked |

> **Responsible by design:** TRUSTLEAD AI does **not** attempt to bypass CAPTCHAs, rotate proxies, or evade website security restrictions.

---

<a id="screenshots"></a>

## 🖼️ Screenshots and Demonstration

**Try it now**

- 🚀 **Live app:** https://trust-lead-ai.vercel.app
- 📘 **API docs:** https://trustlead-ai-backend.onrender.com/docs

> 📸 **Screenshots coming soon.** The gallery will show these five views once the images are added to `docs/screenshots/`:
>
> | Module | File |
> |---|---|
> | Overview Dashboard | `docs/screenshots/overview.png` |
> | Lead Intelligence | `docs/screenshots/lead-intelligence.png` |
> | Evidence Intelligence | `docs/screenshots/evidence-intelligence.png` |
> | Outreach Risk | `docs/screenshots/outreach-risk.png` |
> | Website Intelligence | `docs/screenshots/website-intelligence.png` |

> 🎬 **Demo video:** a 1–2 minute walkthrough for the Caprae challenge is coming soon.

---

<a id="setup"></a>

## 💻 Local Installation and Setup

**Prerequisites:** Python 3.x, Node.js 22, Git.

```bash
# 1. Clone
git clone https://github.com/sakshiii132/TrustLead-AI.git
cd TrustLead-AI
```

**Backend (FastAPI)**

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000` with interactive docs at `http://127.0.0.1:8000/docs`. With no `DATABASE_URL` set, it uses a local SQLite file automatically.

**Frontend (React + Vite)**

```bash
cd frontend
npm install
npm run dev
```

The app runs at `http://localhost:5173` and talks to `http://127.0.0.1:8000` by default.

**Environment variables (placeholders only, never commit real values)**

| Variable | Where | Purpose |
|---|---|---|
| `DATABASE_URL` | Backend (optional) | PostgreSQL connection string, for example `postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require`. Leave unset to use SQLite |
| `VITE_API_BASE_URL` | Frontend (optional) | Backend address. Defaults to `http://127.0.0.1:8000` |

**Optional: migrate local SQLite data to PostgreSQL**

```bash
cd backend
python migrate_sqlite_to_postgres.py           # inspect only (no writes)
python migrate_sqlite_to_postgres.py --apply   # write records to PostgreSQL
```

<details>
<summary><b>Project structure</b></summary>

```text
TrustLead-AI/
├── .github/workflows/ci.yml          # Backend tests + frontend build
├── backend/
│   ├── app/
│   │   ├── main.py                   # FastAPI app, CORS, router registration
│   │   ├── database/db.py            # SQLite / PostgreSQL adapter
│   │   ├── routes/                   # upload, analysis, scoring, privacy,
│   │   │                             # evidence, suppression, website, dashboard
│   │   └── services/                 # lead_scoring, data_quality, evidence,
│   │                                 # privacy, suppression, website_intelligence,
│   │                                 # website_verification, pinned_http
│   ├── tests/                        # Pytest suite
│   ├── migrate_sqlite_to_postgres.py
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── App.jsx                   # Layout and navigation
│       ├── config/api.js             # API base URL
│       ├── components/
│       └── dashboards/               # Overview, Lead, Evidence, Outreach, Website
└── sample_data/sample_leads.csv      # Example lead file
```

</details>

---

<a id="testing"></a>

## ✅ Testing and Validation

```bash
cd backend
python -m pytest -q
```

- **66 automated backend test cases** across 9 test files.
- Coverage areas: API routes, evidence freshness, website fetching, same-site crawling and `robots.txt` handling, IP-pinned HTTP connections, public URL validation, email source attribution, and website intelligence services and API.
- **GitHub Actions** runs the backend tests and a production frontend build on every push and pull request to `main`.

---

<a id="roadmap"></a>

## 🗺️ Roadmap

**✅ Completed**

- Lead scoring, data quality analysis and duplicate detection
- Evidence verification, conflict detection, resolution history and exports
- Privacy masking and suppression-based outreach screening
- SSRF-safe, `robots.txt`-aware public website scanning
- PostgreSQL (Neon) support, migration tooling and cloud deployment
- Automated tests and CI

**🔭 Planned (not yet available)**

- CAPTCHA and access-restriction detection
- Responsible retry and rate-limit handling
- Additional verified enrichment sources
- CRM integrations
- Advanced revenue opportunity reporting
- Background extraction jobs
- More scalable deployment architecture

---

<a id="author"></a>

## 👩‍💻 Author

**Sakshi Parab**
MSc Computer Science student · BSc Computer Science graduate
Focus: Artificial Intelligence · Machine Learning · Generative AI · Data Science · Full-Stack Engineering

<a href="https://linkedin.com/in/sakshiparab06/"><img src="https://img.shields.io/badge/LinkedIn-Sakshi%20Parab-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn"/></a>
<a href="https://github.com/sakshiii132"><img src="https://img.shields.io/badge/GitHub-sakshiii132-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub"/></a>

<div align="center">

<br/>

**⭐ If TRUSTLEAD AI is useful to you, consider starring the repository.**

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:7C3AED,50:2563EB,100:0B1026&height=120&section=footer" alt="" width="100%"/>

</div>
