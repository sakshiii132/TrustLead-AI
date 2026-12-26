<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0B1026,50:2563EB,100:7C3AED&height=220&section=header&text=TRUSTLEAD%20AI&fontSize=56&fontColor=ffffff&animation=fadeIn&fontAlignY=38" alt="TRUSTLEAD AI banner" width="100%">
</p>

# <img src="https://api.iconify.design/lucide/rocket.svg?color=%232563EB" width="28" height="28" alt=""> TRUSTLEAD AI

### Intelligent B2B Lead Generation. Verified Company Intelligence. Smarter Revenue Decisions.

<p align="center">
  <a href="https://trust-lead-ai.vercel.app/">
    <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&duration=2800&pause=900&color=2563EB&center=true&vCenter=true&width=720&height=50&lines=Check+lead+data+quality;Score+opportunities+with+clear+reasons;Compare+evidence+and+spot+conflicts;Screen+contacts+before+outreach" alt="Check lead data quality, score opportunities with clear reasons, compare evidence and spot conflicts, screen contacts before outreach">
  </a>
</p>

[![CI](https://github.com/sakshiii132/trustlead-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/sakshiii132/trustlead-ai/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-storage-003B57?logo=sqlite&logoColor=white)

**[Open the live app](https://trust-lead-ai.vercel.app/)**

**TRUSTLEAD AI is a B2B lead intelligence platform that helps teams decide which company data they can act on.** It checks data quality, scores opportunities with a visible breakdown, scans public company websites, compares evidence from multiple sources and screens contacts against a suppression list, all in one workspace.

> **Better leads are not simply more leads. They are relevant, reliable, verifiable and actionable business opportunities.**

Built for the Caprae Capital / SaaSquatch Leads development challenge, with engineering continued after the initial challenge build.

## Contents

- [Product overview](#product-overview)
- [Screenshots](#screenshots)
- [Core features](#core-features)
- [Why B2B companies need this](#why-b2b-companies-need-this)
- [From lead data to revenue intelligence](#from-lead-data-to-revenue-intelligence)
- [What makes it different](#what-makes-it-different)
- [Who it is for](#who-it-is-for)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Database design](#database-design)
- [Security, performance and reliability](#security-performance-and-reliability)
- [Project structure](#project-structure)
- [Local setup on Windows](#local-setup-on-windows)
- [User guide](#user-guide)
- [Sample data demonstration](#sample-data-demonstration)
- [API reference](#api-reference)
- [Testing](#testing)
- [Deployment](#deployment)
- [Roadmap](#roadmap)
- [Contributing, license and contact](#contributing-license-and-contact)

## Product overview

| | |
|---|---|
| **Problem** | Lead lists arrive incomplete, duplicated, outdated or contradictory, and teams spend selling time checking them |
| **Value** | A quality, evidence and outreach-control layer between raw lead data and sales action |
| **Customers** | B2B sales and RevOps teams, lead generation agencies, search funds and M&A research teams |
| **Difference** | Scores and evidence assessments are rule-based and show their reasoning |
| **Status** | Working single-workspace application. It has no authentication or tenant isolation, so it is **not yet ready for multi-user production use** |

### About this branch

This README describes the `main` branch. The repository also has a `migration/neon-postgres` branch with further backend work that is **not part of `main`**, including PostgreSQL support through `DATABASE_URL`, website scan history, access-restriction detection and CORS access for a hosted frontend. A `deploy/frontend-lead-upgrade` branch holds Lead Intelligence interface changes.

## Screenshots

### Overview

Workspace status and the four capability areas.

![Overview screen](docs/screenshots/overview.png)

### Lead Intelligence

A 100-record, 16-column test file uploaded and ready for analysis.

![Lead Intelligence screen](docs/screenshots/lead-intelligence.png)

### Evidence Intelligence

The same test file analyzed: 248 claim groups, including 52 conflicts and 21 that need review.

![Evidence Intelligence screen](docs/screenshots/evidence-intelligence.png)

### Outreach Risk

Suppression records and dataset contacts ready for bulk screening.

![Outreach Risk screen](docs/screenshots/outreach-risk.png)

### Website Intelligence

A scan of ibm.com: 8 pages, with results marked unverified.

![Website Intelligence screen](docs/screenshots/website-intelligence.png)

## Core features

### <img src="https://api.iconify.design/lucide/database.svg?color=%232563EB" width="20" height="20" alt=""> Lead Intelligence and Data Quality Engine

**What it does**

- Imports CSV and XLSX files up to 10 MB and stores the dataset for reuse across dashboards
- Previews the first 10 rows
- Reports missing values by column, completeness percentage, repeated company names and invalid email formats
- Searches scored leads by company name or priority

| Question | Answer |
|---|---|
| Why it exists | Poor input data weakens every later sales step |
| Problem solved | Finding gaps and duplicates by hand |
| Who benefits | Sales development, RevOps, lead generation agencies |
| Revenue path | Less cleaning time leaves more time for qualified prospects |
| KPIs to track | Hours spent cleaning per list, completeness rate, duplicate rate, bounce rate |

**Current limits:** duplicates are reported, not removed, and matching is exact on the company name (ignoring case and surrounding spaces). Email checks test format only, not deliverability.

### <img src="https://api.iconify.design/lucide/trending-up.svg?color=%232563EB" width="20" height="20" alt=""> Revenue Opportunity Prioritizer

**What it does:** gives each lead a score from 0 to 100, a High, Medium or Low category and a per-signal breakdown.

| Signal | Points | Current rule |
|---|---:|---|
| Industry | 30 | `saas`, `technology` or `software` |
| Employee count | 25 | 25 points for 50 to 500; 15 for 20 to 49 or 501 to 1,000 |
| Revenue | 20 | 20 points from 5,000,000; 10 from 2,000,000 |
| Location | 15 | `mumbai`, `pune` or `bangalore` |
| Data completeness | 10 | Share of the six required fields that are filled |

**High** is 80 or above, **Medium** is 50 to 79, **Low** is below 50.

| Question | Answer |
|---|---|
| Why it exists | Leads do not have equal commercial value |
| Problem solved | Time spread evenly across strong and weak fits |
| Who benefits | Account executives, business development, acquisition researchers |
| Revenue path | Effort goes first to companies closer to the target customer profile |
| KPIs to track | Qualified lead rate, lead-to-opportunity conversion, cost per qualified lead, opportunities per representative |

**Current limits:** the target profile is set in code (`lead_scoring.py`), not in the interface. Text matching is exact, so `Bengaluru` does not match `bangalore`. Revenue must be a plain number and is treated as a single currency. Results keep the file's row order. A score indicates fit and does not predict or guarantee conversion.

### <img src="https://api.iconify.design/lucide/globe.svg?color=%232563EB" width="20" height="20" alt=""> Website Intelligence and Safe Site Verification

**What is automated**

- Scans a public company website: the entry page and up to 7 more relevant pages on the same site
- Extracts a company name candidate, page title, meta description, headings, emails, phone numbers, social profiles and a text excerpt
- Records which pages each email address came from
- Validates every URL and redirect, and blocks private and local network addresses
- Reports pages that failed or were skipped, with the reason

**What needs a person:** confirming that the site belongs to the company and that the extracted details are correct. All results are labelled **unverified**, and none are saved or added to evidence automatically. "Verification" in the code means checking that a URL is safe to fetch, not confirming company identity.

| Question | Answer |
|---|---|
| Why it exists | Lead databases can be outdated or incomplete |
| Problem solved | Opening many pages by hand to research one company |
| Who benefits | Sales researchers, investment analysts, M&A sourcing teams |
| Revenue path | Faster research supports better informed qualification and outreach |
| KPIs to track | Research minutes per account, accounts researched per day, share of records corrected |

**Current limits:** no JavaScript rendering, so script-built sites may return little. Scans run while the request waits. `robots.txt` is applied to internal pages; the entry URL you submit is fetched before it is read.

### <img src="https://api.iconify.design/lucide/search-check.svg?color=%232563EB" width="20" height="20" alt=""> Lead Truth Engine: Evidence Intelligence

**What it does**

- Records claims per company and field, each with a source, source type, URL and date checked
- Rates source reliability by type: regulatory filing (90), official website (85), customer CRM (70), third-party directory (55), unknown (30)
- Classifies freshness: **fresh** (30 days or less), **aging** (31 to 90), **stale** (over 90), **unknown** or **invalid date**
- Classifies each claim group as **consistent**, **conflict**, **insufficient evidence** or **requires review**
- Counts repeat claims from one domain or source name once
- Compares revenue with currency awareness; an amount with no identifiable currency is sent to review
- Gives an evidence strength score from source count, agreement, reliability and freshness
- Saves human conflict resolutions with reviewer, reason and time
- Exports JSON and CSV

| Question | Answer |
|---|---|
| Why it exists | A record is only as useful as the information behind it |
| Problem solved | Sources that disagree about headcount or revenue, with no record of which was accepted |
| Who benefits | RevOps, analysts, search funds, private equity research teams |
| Revenue path | Fewer pursuits based on stale or contradictory data |
| KPIs to track | Unresolved conflicts, share of stale evidence, disqualifications caused by wrong data |

**Current limits:** the scores are heuristics, not the probability that a claim is true. A live analysis compares the claims in that submission; export reports analyze all saved evidence. A saved resolution is kept as an audit record and does not change the group's status or score. Reviewer names are typed text, not authenticated identities.

### <img src="https://api.iconify.design/lucide/shield-check.svg?color=%232563EB" width="20" height="20" alt=""> Outreach Intelligence Guard: Privacy and Suppression

**What it does**

- Detects emails and phone numbers in columns named for them and masks them in the privacy report
- Keeps a suppression list for companies, emails and phone numbers, with reason and author
- Screens a whole dataset's companies and emails as **blocked** or **clear**
- Deactivates suppression records without deleting them
- Through the API, records outreach, refuses it for suppressed identifiers (HTTP 409) and returns previous outreach

| Question | Answer |
|---|---|
| Why it exists | Generating a lead is only part of selling; teams must also respect opt-outs and restrictions |
| Problem solved | Contacting people or companies who should not be contacted |
| Who benefits | Sales teams, agencies, operations and privacy owners |
| Revenue path | Protects sender reputation and customer trust, and reduces wasted touches |
| KPIs to track | Suppressed contacts caught before sending, complaint rate, opt-out violations |

**Current limits**

- Matching is exact after normalization. Phone numbers compare digit for digit, so a number with a country code does not match the same number without it.
- Bulk screening does not check phone numbers.
- A deactivated identifier cannot currently be added again.
- Masking applies to the privacy report only; previews and dataset retrieval show the original values. Phone numbers stored as numbers, rather than text, are not masked.
- Outreach recording and history have no screen in the interface yet.

These are operational controls. They do not provide or certify legal compliance.

### <img src="https://api.iconify.design/lucide/package.svg?color=%232563EB" width="20" height="20" alt=""> Data Import and Export

- **Import:** CSV and XLSX, with validation and preview
- **Shared dataset:** upload once in Lead Intelligence, then analyze it in Evidence Intelligence and screen it in Outreach Risk
- **Export:** evidence reports as JSON and CSV, with spreadsheet formula injection protection in the CSV

| Question | Answer |
|---|---|
| Why it exists | Teams already work in spreadsheets |
| Problem solved | Re-entering or re-uploading the same list |
| Who benefits | Anyone moving data between tools |
| Revenue path | Lower handling cost per list |
| KPIs to track | Time from file received to first qualified shortlist |

**Current limits:** lead scores, quality reports and website scans cannot yet be exported from the application.

## Why B2B companies need this

B2B selling involves fewer, larger and slower decisions than impulse buying, so effort spent on the wrong account is costly. Any B2B team that works from lead lists faces some of these questions:

| Question before acting on a lead | Cost of getting it wrong | How TRUSTLEAD AI helps |
|---|---|---|
| Is the record complete and unique? | Bounced emails and repeated contact | Data quality report |
| Is this company a good fit? | Selling time spent on weak prospects | Explainable scoring |
| Are the facts current and consistent? | Pitches built on wrong headcount or revenue | Evidence freshness and conflict detection |
| What does the company say about itself? | Generic, poorly informed outreach | Website Intelligence |
| Are we allowed to contact them? | Complaints and damaged trust | Suppression screening |

**Why it matters as a company grows:** more lists and more people mean more chances to repeat a mistake. A shared quality, evidence and suppression step gives the team one consistent check before outreach. Its value depends on the team's data and process, so measure it with the KPIs below.

## From lead data to revenue intelligence

| Business challenge | TRUSTLEAD AI capability | Potential business impact |
|---|---|---|
| Poor-quality leads | Data Quality Engine | Less manual cleaning |
| Low-fit prospects | Revenue Opportunity Prioritizer | Better sales focus |
| Unchecked company details | Website Intelligence | Better prospect research |
| Conflicting company information | Evidence Intelligence | Better supported decisions |
| Risky outreach records | Outreach Intelligence Guard | Stronger outreach controls |
| Fragmented lead workflows | Unified workspace | Less switching and rework |

### How value could be created

- **Qualified lead throughput:** cleaning and scoring shorten the path from list to shortlist
- **Sales capacity:** research time can move to conversations
- **Acquisition efficiency:** less spend goes to unsuitable or unreachable records
- **Conversion and retention:** better supported information can improve targeting and customer trust
- **Operating cost:** fewer manual checks and repeated imports

These are mechanisms to test. **No revenue or conversion improvement has been measured for this product.**

### Measuring the impact

```text
Qualified Lead Rate     = Qualified Leads / Total Leads × 100
Lead Conversion Rate    = Converted Leads / Total Leads × 100
Cost per Qualified Lead = Total Lead Generation Cost / Qualified Leads
```

**Hypothetical example, not a result:** a team spends ₹50,000 on 1,000 leads.

| Scenario | Qualified leads | Qualified lead rate | Cost per qualified lead |
|---|---:|---:|---:|
| Assumed baseline | 200 | 20% | ₹250 |
| Assumed after better filtering, same spend | 250 | 25% | ₹200 |

To validate, record these values before adoption and compare them over similar campaigns.

## What makes it different

Prospecting and enrichment tools such as Apollo and Clay are widely used to find companies, enrich records and build outreach lists. TRUSTLEAD AI is designed to **complement** that work as an intelligence and quality-control layer. It does not replace those tools and has no direct integration with them; data moves by CSV or XLSX.

| Stage | Prospecting and enrichment | TRUSTLEAD AI's focus |
|---|---|---|
| Starting point | Who could we contact? | Can we rely on this record? |
| Records | Find and enrich | Organize and assess quality |
| Selection | Build prospect lists | Explain opportunity fit |
| Facts | Add attributes | Track evidence and surface conflicts |
| Outreach | Prepare campaigns | Screen against suppression rules |

The three differentiators are the **Lead Truth Engine**, the **Revenue Opportunity Prioritizer** and the **Outreach Intelligence Guard**.

## Who it is for

| User | Example use |
|---|---|
| B2B SaaS sales teams | Score an imported event list before assigning it |
| Business development | Research a partner's public website and record what was found |
| Lead generation agencies | Check list quality and suppressions before delivery |
| Search funds | Organize employee count, revenue and website evidence for possible acquisition targets |
| Private equity and M&A teams | Surface conflicting company facts before deeper review |
| Investment analysts | Export an evidence trail with sources and dates |
| Revenue operations | Set a repeatable quality and screening step |

Acquisition use supports initial screening only. It is not financial, legal or commercial due diligence, and the default scoring profile must be changed to fit an investment thesis.

## Architecture

```mermaid
flowchart TD
    U([User]) --> FE[React and Vite frontend]
    FE -->|JSON and file uploads over HTTP| API[FastAPI application]

    API --> R1[Upload and dataset routes]
    API --> R2[Quality, scoring and privacy routes]
    API --> R3[Evidence routes]
    API --> R4[Suppression routes]
    API --> R5[Website Intelligence route]
    API --> R6[Dashboard route]

    R2 --> S2[Data quality, lead scoring and privacy services]
    R3 --> S3[Evidence service]
    R4 --> S4[Suppression service]
    R5 --> S5[URL validation, pinned HTTP and extraction services]
    R6 --> S2

    R1 --> DB[(SQLite)]
    R3 --> DB
    R6 --> DB
    S3 --> DB
    S4 --> DB

    S5 -->|validated public HTTP and HTTPS| WEB([Company websites])
```

- The frontend calls the REST API with `fetch`. The API address comes from `VITE_API_BASE_URL`.
- Routes validate requests and call Python services; evidence export routes also build the files.
- Quality, scoring and privacy endpoints analyze the uploaded file in memory and do not save results.
- After an upload, the browser keeps the dataset ID in `localStorage` so other dashboards can load it.
- Only Website Intelligence contacts outside websites.

## Technology stack

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=2200&pause=800&color=7C3AED&center=true&vCenter=true&multiline=true&repeat=true&width=760&height=170&lines=Frontend%3A%20React%2019%20%C2%B7%20Vite%208%20%C2%B7%20JavaScript%20%C2%B7%20CSS;Backend%3A%20Python%20%C2%B7%20FastAPI%20%C2%B7%20Pydantic%20%C2%B7%20Pandas;Data%20and%20web%3A%20SQLite%20%C2%B7%20openpyxl%20%C2%B7%20BeautifulSoup4;Quality%3A%20Pytest%20%C2%B7%20ESLint%20%C2%B7%20GitHub%20Actions" alt="Frontend: React 19 · Vite 8 · JavaScript · CSS. Backend: Python · FastAPI · Pydantic · Pandas. Data and web: SQLite · openpyxl · BeautifulSoup4. Quality: Pytest · ESLint · GitHub Actions" width="100%">
</p>

| Technology | Layer | Purpose | Why it suits this project |
|---|---|---|---|
| Python | Backend | Application and analysis logic | Strong data-processing ecosystem |
| FastAPI | API | REST endpoints and interactive docs | Typed validation and automatic Swagger UI |
| Uvicorn | Server | Runs the ASGI application | Lightweight and standard for FastAPI |
| Pydantic | API | JSON request schemas | Rejects malformed input early |
| Pandas | Data | Reads and analyzes tables | Concise column-level analysis |
| openpyxl | Data | Reads XLSX files | Excel support through Pandas |
| python-multipart | API | Receives file uploads | Required by FastAPI for uploads |
| SQLite | Storage | Datasets, evidence and suppression | No separate database server |
| `http.client`, `ssl`, `certifi` | Website fetching | IP-pinned HTTP and HTTPS | Control over which address is connected to |
| BeautifulSoup4 | Website parsing | Extracts page content | Tolerates imperfect HTML |
| React 19 | Frontend | Dashboards | Reusable stateful components |
| Vite 8 | Frontend tooling | Development server and build | Fast feedback and static output |
| JavaScript and CSS | Frontend | Behaviour and styling | Small dependency footprint |
| Lucide React | Frontend | Icons | Consistent icon set |
| Pytest | Testing | Backend tests | Concise tests and fixtures |
| HTTPX | Testing | Used by FastAPI's test client | Tests the API without a running server |
| ESLint | Quality | Frontend linting | Catches common React mistakes |
| GitHub Actions | CI | Backend tests and frontend build | Runs on pushes and pull requests to `main` |

Exact versions are in [`backend/requirements.txt`](backend/requirements.txt) and [`frontend/package-lock.json`](frontend/package-lock.json). Docker is not configured.

## Database design

The database is created automatically at `backend/app/database/trustlead.db` when the application starts. It is excluded from Git.

```mermaid
erDiagram
    datasets ||--o{ dataset_records : contains
    datasets |o--o{ evidence_history : "may originate"

    datasets {
        TEXT id PK
        TEXT organization_id
        TEXT filename
        TEXT file_type
        INTEGER total_records
        INTEGER total_columns
        TEXT columns_json
        TEXT uploaded_at
    }
    dataset_records {
        INTEGER id PK
        TEXT dataset_id FK
        INTEGER row_number
        TEXT record_json
    }
    evidence_history {
        INTEGER id PK
        TEXT company
        TEXT field
        TEXT value
        TEXT source
        TEXT source_type
        TEXT source_url
        TEXT checked_at
        TEXT recorded_at
        TEXT dataset_id
    }
    conflict_resolutions {
        INTEGER id PK
        TEXT company
        TEXT field
        TEXT selected_value
        TEXT reviewer
        TEXT reason
        TEXT resolved_at
    }
    suppression_records {
        INTEGER id PK
        TEXT organization_id
        TEXT entity_type
        TEXT identifier
        TEXT normalized_identifier
        TEXT reason
        TEXT added_by
        INTEGER active
        TEXT created_at
    }
    outreach_history {
        INTEGER id PK
        TEXT organization_id
        TEXT entity_type
        TEXT identifier
        TEXT normalized_identifier
        TEXT channel
        TEXT campaign
        TEXT outcome
        TEXT contacted_at
    }
```

- Each uploaded row is stored as JSON and linked to its dataset by `dataset_id`.
- Re-analyzing a dataset updates its existing evidence claims instead of duplicating them.
- Claims submitted by hand are appended each time.
- Suppression records are unique per organization, type and normalized identifier.
- `evidence_history.dataset_id` is a logical link, not an enforced foreign key.
- `organization_id` is a client-supplied label. **It is not tenant isolation.**

**Why SQLite:** it needs no setup, which suits a short challenge time box and a single-user workspace. It persists only as long as the disk holding the file, and it is not a multi-tenant database for concurrent SaaS traffic.

**PostgreSQL path (planned for `main`):** merge and review the work on `migration/neon-postgres`, then add versioned schema migrations, authenticated tenant IDs on every table, access policies, connection pooling and backups.

## Security, performance and reliability

### Implemented safeguards

| Area | Mechanism |
|---|---|
| URL validation | HTTP and HTTPS only; no embedded credentials or localhost; every resolved IP must be publicly routable |
| SSRF protection | Connections go only to the validated IPs, which counters DNS rebinding; TLS certificates are still checked against the hostname |
| Redirects | At most 3, each revalidated; internal-page redirects cannot leave the original site |
| Timeouts | 5 seconds to connect, 10 seconds per socket read |
| Response limits | 2 MB per page, 8 MB per scan, 512 KB for `robots.txt` |
| Crawl limits | 8 pages; `robots.txt` applied to internal pages; crawling of internal pages stops if it cannot be read or asks for more than a 2 second delay |
| Uploads | CSV or XLSX, 10 MB; upload and quality endpoints also limit files to 100 columns |
| Input validation | Pydantic length and count limits, up to 1,000 evidence records per request |
| SQL | Values are passed as query parameters |
| CSV export | Cells beginning with `=`, `+`, `-` or `@` are prefixed with an apostrophe |
| Errors | Unexpected scan errors return a generic message |

### Known gaps

- No authentication, authorization or rate limiting. Anyone who can reach the API can read and change its data.
- Uploaded personal data is stored unencrypted by the application, with no deletion or retention feature.
- Scoring and privacy endpoints read the whole file before checking its size.
- There is no overall time limit on a website scan.
- There is no cache. Each scan fetches the site again, and dashboard metrics are recalculated per request.
- Bulk screening sends one request per company and email, which will not suit large lists.

**Do not upload real personal or confidential data to a publicly reachable instance** until access control exists.

**Scaling order:** authentication and rate limits, PostgreSQL, a bulk screening endpoint, background jobs for scans, then Redis caching if measurements justify it.

## Project structure

```text
trustlead-ai/
├── .github/workflows/ci.yml        Backend tests and frontend build
├── backend/
│   ├── app/
│   │   ├── main.py                 App setup, CORS, routers, health
│   │   ├── database/db.py          SQLite connection and schema
│   │   ├── routes/
│   │   │   ├── analysis.py         Data quality
│   │   │   ├── dashboard.py        Overview metrics
│   │   │   ├── evidence.py         Evidence, resolution, export
│   │   │   ├── privacy.py          PII detection and masking
│   │   │   ├── scoring.py          Lead scoring
│   │   │   ├── suppression.py      Suppression and outreach
│   │   │   ├── upload.py           Upload and dataset retrieval
│   │   │   └── website_intelligence.py
│   │   └── services/
│   │       ├── data_quality.py
│   │       ├── evidence.py         Freshness, reliability, conflicts
│   │       ├── lead_scoring.py     Scoring rules
│   │       ├── pinned_http.py      IP-pinned connections
│   │       ├── privacy.py
│   │       ├── suppression.py
│   │       ├── website_intelligence.py   Fetching, crawling, extraction
│   │       └── website_verification.py   Public URL validation
│   ├── tests/                      Nine Pytest files
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── main.jsx                React entry point
│   │   ├── App.jsx                 Layout and navigation
│   │   ├── config/api.js           API base URL
│   │   ├── components/LeadProgress.jsx
│   │   └── dashboards/             Overview, Lead Intelligence, Evidence,
│   │                               Outreach Risk, Website Intelligence
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── sample_data/sample_leads.csv
```

## Local setup on Windows

### Prerequisites

- Git
- Python 3.14 (the version used by CI)
- Node.js 22.12 or later, with npm
- VS Code or another editor

```powershell
git --version
py -3.14 --version
node --version
npm --version
```

### 1. Clone

```powershell
git clone https://github.com/sakshiii132/trustlead-ai.git
Set-Location trustlead-ai
```

### 2. Start the backend

```powershell
Set-Location backend
py -3.14 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

| Service | Address |
|---|---|
| Backend | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| Health | http://127.0.0.1:8000/health |

### 3. Start the frontend

Open a second PowerShell window in the repository root:

```powershell
Set-Location frontend
npm ci
npm run dev -- --port 5173 --strictPort
```

Open **http://localhost:5173**. Use `localhost`, not `127.0.0.1`, because only that origin is allowed by CORS.

### Configuration

The backend on `main` reads no environment variables. The frontend has one optional variable:

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Backend address |

To override it for local work, run this in `frontend`, then restart Vite:

```powershell
Set-Content -Path .env.local -Value "VITE_API_BASE_URL=http://127.0.0.1:8000"
```

Never put secrets in `VITE_` variables; they are included in the browser bundle.

### Troubleshooting

| Symptom | What to do |
|---|---|
| `py -3.14` not found | Run `py --list`, install Python 3.14, then recreate `venv` |
| Activation is blocked | Run the `Set-ExecutionPolicy` line above in the same window |
| `ModuleNotFoundError: app` | Run commands from the `backend` folder |
| Missing Python package | Activate `venv`, then `python -m pip install -r requirements.txt` |
| Port 8000 is busy | Run `Get-NetTCPConnection -LocalPort 8000` and stop the owning process, or change the port and `VITE_API_BASE_URL` |
| Port 5173 is busy | Stop the other process; another port is blocked by CORS |
| "Backend offline" | Open the health address and confirm Uvicorn is running |
| CORS error | Open the app at `http://localhost:5173`, or add your origin to `allow_origins` in `main.py` |
| Vite dependency error | Check the Node version, delete `node_modules` with `Remove-Item -Recurse -Force node_modules`, run `npm ci` |
| Database needs a reset | Stop the backend, then run `Remove-Item app\database\trustlead.db` in `backend`. This deletes all stored data |
| Frontend calls the wrong API | Check `.env.local`, restart Vite; rebuild for production |

## User guide

| Step | Action | What you see |
|---|---|---|
| 1. <img src="https://api.iconify.design/lucide/house.svg?color=%232563EB" width="20" height="20" alt=""> Open the workspace | Go to **Overview** | Backend status, record and evidence counts, data completeness, active suppressions |
| 2. <img src="https://api.iconify.design/lucide/target.svg?color=%232563EB" width="20" height="20" alt=""> Open Lead Intelligence | Use the sidebar | An upload area with progress steps |
| 3. <img src="https://api.iconify.design/lucide/upload.svg?color=%232563EB" width="20" height="20" alt=""> Upload | Choose a CSV or XLSX, select **Upload dataset** | Row and column counts and a preview |
| 4. <img src="https://api.iconify.design/lucide/database.svg?color=%232563EB" width="20" height="20" alt=""> Check quality | Run data quality analysis | Completeness, missing values, duplicates, invalid emails |
| 5. <img src="https://api.iconify.design/lucide/chart-column.svg?color=%232563EB" width="20" height="20" alt=""> Score leads | Run lead scoring | Scores, categories and breakdowns; needs `company`, `industry`, `location`, `employees`, `revenue`, `email` |
| 6. <img src="https://api.iconify.design/lucide/lock.svg?color=%232563EB" width="20" height="20" alt=""> Check privacy | Run privacy analysis | Detected fields and a masked table |
| 7. <img src="https://api.iconify.design/lucide/globe.svg?color=%232563EB" width="20" height="20" alt=""> Research a site | Open **Website Intelligence**, enter a full URL | Unverified company details and a crawl report |
| 8. <img src="https://api.iconify.design/lucide/search-check.svg?color=%232563EB" width="20" height="20" alt=""> Review evidence | Open **Evidence Intelligence**; analyze the shared dataset or add claims | Claim groups with status and strength |
| 9. <img src="https://api.iconify.design/lucide/scale.svg?color=%232563EB" width="20" height="20" alt=""> Resolve conflicts | Pick a value, give a reason, save | An entry in resolution history |
| 10. <img src="https://api.iconify.design/lucide/shield-check.svg?color=%232563EB" width="20" height="20" alt=""> Screen outreach | In **Outreach Risk**, add suppressions and run bulk screening | Blocked and clear contacts |
| 11. <img src="https://api.iconify.design/lucide/download.svg?color=%232563EB" width="20" height="20" alt=""> Export | In Evidence Intelligence, select **Export JSON** or **Export CSV** | A downloaded evidence report |

The website scan count on Overview is not tracked on `main`, and the Overview card for Website Intelligence still says no endpoint exists. Use the sidebar to open the working page. The "Workspace Admin" profile is a fixed label, not a signed-in user.

## Sample data demonstration

[`sample_data/sample_leads.csv`](sample_data/sample_leads.csv) holds four fictional records with the fields `company`, `industry`, `location`, `employees`, `revenue` and `email`.

With the current scoring rules, the expected results are:

| Company | Score | Category |
|---|---:|---|
| AlphaTech | 100 | High |
| BetaWorks | 60 | Medium |
| CloudNova | 100 | High |
| DataBridge | 25 | Low |

**A short tour**

1. Upload the file in Lead Intelligence and run quality, scoring and privacy analysis.
2. In Evidence Intelligence, analyze the shared dataset. With a single source, expect "insufficient evidence", and revenue to need review because it has no currency.
3. To see a conflict, submit two claims for `AlphaTech` and field `employees` with values `120` and `200` from different sources, then resolve it.
4. In Outreach Risk, suppress `contact@example.com` and run bulk screening. AlphaTech is blocked.
5. Export the evidence report.

## API reference

Swagger UI at http://127.0.0.1:8000/docs lists request schemas and lets you try each endpoint. Upload endpoints take a multipart field named `file`.

### Service and data

| Method | Endpoint | Purpose | Request and response |
|---|---|---|---|
| GET | `/` | Service information | Name and running status |
| GET | `/health` | Health check | `status`, `service` |
| POST | `/api/upload` | Store a dataset | File; returns `dataset_id`, columns, preview |
| GET | `/api/datasets/{dataset_id}` | Retrieve a dataset | Metadata and all records |
| GET | `/api/dashboard/metrics` | Overview metrics | Counts and latest completeness |

### Analysis

| Method | Endpoint | Purpose | Request and response |
|---|---|---|---|
| POST | `/api/analyze` | Data quality | File; returns quality report |
| POST | `/api/scoring/analyze` | Lead scoring | File with required columns; returns scores |
| POST | `/api/privacy/analyze` | PII analysis | File; returns counts and masked data |
| POST | `/api/website-intelligence/scan` | Scan a website | `{"url": "..."}`; returns intelligence and crawl summary. 400 for unsafe URLs, 502 for failed scans |

### Evidence and export

| Method | Endpoint | Purpose | Request and response |
|---|---|---|---|
| POST | `/api/evidence/analyze` | Save and compare claims | `records[]`: `company`, `field`, `value`, `source`; optional `source_type`, `source_url`, `checked_at` |
| POST | `/api/evidence/dataset/{dataset_id}/analyze` | Turn a dataset into claims | Path ID; returns report |
| POST | `/api/evidence/resolve` | Save a resolution | `company`, `field`, `selected_value`, `reviewer`; optional `reason` |
| GET | `/api/evidence/history` | Resolution history | Optional `company` query |
| GET | `/api/evidence/export/json` | Export report | Optional `company` query; JSON file |
| GET | `/api/evidence/export/csv` | Export report | Optional `company` query; CSV file |

### Suppression and outreach

| Method | Endpoint | Purpose | Request and response |
|---|---|---|---|
| POST | `/api/suppression/add` | Add a record | `entity_type`, `identifier`, `reason`, `added_by`; 409 if it exists |
| GET | `/api/suppression/records` | List records | Queries: `organization_id`, `entity_type`, `active` |
| PATCH | `/api/suppression/records/{record_id}/deactivate` | Deactivate | Query: `organization_id` |
| POST | `/api/suppression/check` | Check an identifier | `entity_type`, `identifier` |
| POST | `/api/suppression/outreach` | Record outreach | `entity_type`, `identifier`, `channel`; optional `campaign`, `outcome`; 409 if suppressed |
| POST | `/api/suppression/outreach/check` | Previous outreach | `entity_type`, `identifier` |

`entity_type` is `company`, `email` or `phone`. JSON bodies also accept `organization_id`, default `default`.

### PowerShell examples

```powershell
curl.exe -F "file=@sample_data/sample_leads.csv" http://127.0.0.1:8000/api/scoring/analyze
```

```powershell
$body = @{
  entity_type = "email"
  identifier  = "contact@example.com"
  reason      = "Opt-out request"
  added_by    = "Demo user"
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/suppression/add -ContentType "application/json" -Body $body
```

```powershell
$body = @{ url = "https://example.com" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/website-intelligence/scan -ContentType "application/json" -Body $body
```

## Testing

From `backend`, with the virtual environment active:

```powershell
python -m pytest -q
```

| Test file | Covers |
|---|---|
| `test_api.py` | Health, upload, quality, privacy, scoring, evidence export, suppression lifecycle, repeat dataset analysis |
| `test_email_sources.py` | Email source attribution |
| `test_evidence_currency.py` | Currency-aware revenue comparison |
| `test_pinned_http.py` | IP pinning and TLS checks |
| `test_website_crawling.py` | Crawl limits, `robots.txt`, redirect boundaries |
| `test_website_fetching.py` | Size limits and redirect revalidation |
| `test_website_intelligence.py` | Content extraction |
| `test_website_intelligence_api.py` | Scan endpoint success and errors |
| `test_website_verification.py` | Unsafe URL rejection |

API tests use the same SQLite file as the local application and leave some records in it. Back up the file first if its contents matter.

Frontend checks, from `frontend`:

```powershell
npm run lint
npm run build
```

CI runs the backend tests and the frontend build. It does not run the linter, and there are no frontend tests.

## Deployment

The intended topology is a static frontend on **Vercel** and a Python web service on **Render**. **The repository contains no Vercel, Render or Docker configuration**, so hosting settings live in those dashboards. The values below are recommended settings, not a record of the current ones.

| Setting | Frontend (static hosting) | Backend (application hosting) |
|---|---|---|
| What runs | Prebuilt HTML, JS and CSS | A continuously running Python process |
| Root directory | `frontend` | `backend` |
| Build | `npm ci && npm run build` | `pip install -r requirements.txt` |
| Output or start | `dist` | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Environment | `VITE_API_BASE_URL` = backend HTTPS address | Python 3.14 |

**Before deploying from `main`**

1. Add the frontend's HTTPS origin to `allow_origins` in `backend/app/main.py`. It currently allows only `http://localhost:5173`, so a hosted frontend will be blocked.
2. Plan for persistence. On a host with a temporary file system, SQLite data is lost on restart or redeploy.
3. Add access control before storing real data.

**Verify:** open the backend `/health` address, then the frontend, and confirm it shows "Backend connected". Rebuild the frontend after changing `VITE_API_BASE_URL`.

**Why not AWS:** AWS was not used for this deployment because the AWS free plan available to the author had expired. Vercel and Render were used instead.

**Possible future cloud architecture (planned):** PostgreSQL for durable data, object storage for uploaded files, a job queue for large scans, Redis for caching, and AWS or another provider as load requires.

## Roadmap

| Phase | Scope | Status |
|---|---|---|
| **1. Current foundation** | Upload, data quality, rule-based scoring, website scanning, evidence and conflicts, suppression screening, evidence export, CI | Implemented on `main` |
| **2. Intelligence expansion** | More data sources, better company matching, enrichment workflows, advanced evidence confidence, configurable customer profiles, lead and report export | Planned |
| **3. Enterprise readiness** | PostgreSQL, authentication, multi-tenancy, role-based access, audit logs, Redis caching, background jobs, CRM integrations | Planned |
| **4. Revenue intelligence** | Predictive prioritization, sales performance analytics, automated reports, search fund acquisition screening, workflow automation | Planned |

## Contributing, license and contact

### Contributing

```powershell
git switch -c feature/short-description
# make changes, then from backend:
python -m pytest -q
# from frontend:
npm run lint
npm run build
```

Keep each change focused, add tests for backend behaviour, never commit `.env` files or databases, and open a pull request against `main`.

### License

The repository does not currently include a license file. Contact the author before reusing the code.

### Contact

**Sakshi Parab**, MSc Computer Science student

- GitHub: [sakshiii132](https://github.com/sakshiii132)
- LinkedIn: [sakshiparab06](https://linkedin.com/in/sakshiparab06/)
- Repository: [trustlead-ai](https://github.com/sakshiii132/trustlead-ai)

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:7C3AED,50:2563EB,100:0B1026&height=120&section=footer" alt="" width="100%">
</p>
