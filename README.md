# ResumeTailor 🚀
### Local-First ATS Resume Tailoring Engine & Companion Analyzer

**ResumeTailor** is a local-first, full-stack Python service running on Windows at `http://127.0.0.1:8001`. It accepts a target job role and optional job description (via an interactive Web UI and a clean REST API for external services such as `JobScout`), analyzes role requirements, performs gap analysis against a candidate profile database, synthesizes realistic role-aligned projects when needed, generates an ATS-optimized Microsoft Word (`.docx`) resume with optional automated PDF (`.pdf`) conversion, and returns a companion breakdown of all included projects and newly prioritized skills.

---

## 🌟 Key Highlights & Architecture

- **Local-First & Privacy Preserving**: Operates on a local SQLite database by default with zero external data leakage.
- **Pluggable LLM Provider Adapter**:
  - Built-in **Intelligent Heuristic Fallback Engine**: Works 100% out of the box with **zero API keys** or external dependencies.
  - Optional support for **Google Gemini API**, **OpenAI-compatible APIs**, or local **Ollama** endpoints via `.env`.
- **ATS-Optimized Native Word Document Generation**:
  - Programmatically built via `python-docx` with crisp typography (Segoe UI/Calibri), structured contact headers, executive summary, categorized technical skills, and metric-driven bullet points.
- **Automated PDF Export with Graceful Fallback**:
  - Attempts native Windows conversion via `docx2pdf` (Microsoft Word) or LibreOffice headless (`soffice`).
  - If neither converter is installed, fails gracefully with a non-fatal advisory without interrupting resume generation.
- **Transparent Gap Analysis**:
  - Never silently rewrites facts.
  - Distinguishes between **Existing** projects and **Generated Blueprints** with explicit `is_generated=True` flags and `[Suggested/Generated Project]` metadata.
  - Categorizes missing skills into **Critical** and **Recommended** tiers with tailored interview preparation notes.
- **Clean Repository DAO Architecture**:
  - Parameterized `?` queries everywhere to prevent SQL injection.
  - Clean repository abstraction layer ready for SQLite or MySQL swapping.

---

## 🏗️ Project Structure

```text
ResumeTailor/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI service, lifespan, CORS, Web & REST endpoints
│   ├── db.py              # SQLite repository layer, tables, and realistic seed data
│   ├── schemas.py         # Pydantic v2 data models and validation
│   ├── llm_service.py     # LLM provider adapter + rule-based heuristic gap analyzer
│   ├── docx_generator.py  # ATS-friendly Microsoft Word (.docx) document builder
│   └── pdf_converter.py   # docx2pdf & LibreOffice converter with process isolation
├── templates/
│   └── index.html         # Modern responsive Web UI with tabs and quick role presets
├── static/
│   ├── styles.css         # Clean UI styling, badge indicators, cards, and modal dialogs
│   └── app.js             # Client-side AJAX controller, state management, and toast notifications
├── outputs/
│   └── resumes/           # Generated .docx and .pdf output artifacts
├── tests/
│   └── test_pipeline.py   # Comprehensive 11-test suite verifying the full pipeline
├── requirements.txt       # Production dependencies
├── .env.example           # Environment template
├── .env                   # Local active environment configuration
└── README.md              # Documentation and Windows setup guide
```

---

## 🚀 Quickstart Guide (Windows PowerShell)

### 1. Prerequisites
- Python 3.11+ installed and available on PATH (`python --version`).

### 2. Clone / Open Workspace
```powershell
cd d:\Workspace\Projects\ResumeTailor
```

### 3. Create & Activate Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 4. Install Dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 5. Configure Environment Variables
Copy `.env.example` to `.env` (already pre-configured for local heuristic mode):
```powershell
Copy-Item .env.example .env
```

To configure an external LLM (optional):
```ini
# For Google Gemini:
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key_here

# For OpenAI or compatible endpoints (e.g. Groq, OpenRouter):
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini

# For Local Ollama:
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3:latest

# Default (Runs locally with zero external API keys):
LLM_PROVIDER=heuristic
```

### 6. Run the Web Service
Launch the Uvicorn server on port `8001`:
```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

Open your browser and navigate to:
👉 **`http://127.0.0.1:8001`**

---

## 🧪 Running Automated Tests

Run the full end-to-end test suite:
```powershell
python -m pytest tests/test_pipeline.py -v
```

All 11 tests will execute and pass, verifying:
- Database initialization and realistic seed data injection
- Heuristic and natural language requirement extraction
- Relevance scoring, gap analysis, and realistic project generation
- Programmatic Word `.docx` generation with correct section structures
- Safe PDF conversion handling
- FastAPI Web UI route (`GET /`)
- Core Resume Tailoring endpoint (`POST /api/generate`)
- File download endpoints (`GET /api/download/{run_id}/docx` and `pdf`)
- Profile, Projects, and Skills CRUD operations

---

## 🔌 REST API Reference (For External Services like `JobScout`)

### 1. Tailor Resume & Companion Breakdown
**Endpoint**: `POST /api/generate`  
**Content-Type**: `application/json`

#### Request Body
```json
{
  "target_role": "Senior Distributed Backend Engineer",
  "job_description": "Looking for a Senior Backend Engineer to architect high-throughput microservices using Python, FastAPI, Redis, Kafka, and PostgreSQL. Must have deep experience in distributed systems, API rate-limiting, and AWS deployments.",
  "export_pdf": true
}
```

#### PowerShell Invocation Example
```powershell
$Body = @{
    target_role = "Senior Distributed Backend Engineer"
    job_description = "Must know Python, FastAPI, Redis, and Apache Kafka."
    export_pdf = $true
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8001/api/generate" -ContentType "application/json" -Body $Body
```

#### Response (200 OK)
```json
{
  "run_id": 1,
  "target_role": "Senior Distributed Backend Engineer",
  "docx_path": "outputs/resumes/resume_senior_distributed_backend_engineer_20261129_170000.docx",
  "pdf_path": null,
  "pdf_warning": "PDF conversion requires Microsoft Word (via docx2pdf) or LibreOffice ('soffice') installed on Windows...",
  "docx_download_url": "/api/download/1/docx",
  "pdf_download_url": null,
  "included_projects": [
    {
      "id": 1,
      "title": "CloudScale Distributed Rate Limiter & Edge Gateway",
      "domain": "Distributed Systems & Cloud Backend",
      "tech_stack": ["Python", "FastAPI", "Redis", "Docker", "gRPC", "Prometheus"],
      "summary": "High-throughput token-bucket rate limiter and reverse-proxy gateway...",
      "bullets": [
        "Architected an asynchronous distributed rate limiter handling 45,000+ requests/sec...",
        "Decreased edge gateway p99 response latency by 38%...",
        "Containerized multi-service deployment with Docker Compose..."
      ],
      "is_generated": false,
      "source": "Existing",
      "fit_rationale": "High match (9.0 pts) with role requirements including Python, FastAPI, Redis."
    },
    {
      "id": 5,
      "title": "[Suggested/Generated Project] High-Throughput Event-Driven Order Processing Engine",
      "domain": "Distributed Systems & Event-Driven Architecture",
      "tech_stack": ["Python", "FastAPI", "Apache Kafka", "PostgreSQL", "Redis", "Docker"],
      "summary": "Asynchronous microservices platform processing bursty order streams...",
      "bullets": [
        "Architected event-driven ingestion pipeline with Kafka and FastAPI, processing 30,000+ orders/min...",
        "Implemented distributed 2-phase commit and transactional outbox pattern...",
        "Integrated OpenTelemetry and Redis caching layer, reducing duplicate queries by 64%."
      ],
      "is_generated": true,
      "source": "Generated",
      "fit_rationale": "Demonstrates high-volume transaction processing, distributed consistency, and event-driven architecture."
    }
  ],
  "added_skills": [
    {
      "name": "Apache Kafka",
      "category": "Core Requirements",
      "priority": "Critical",
      "reason": "Mandatory requirement for 'Senior Distributed Backend Engineer' not present in primary profile.",
      "prep_notes": "Review fundamentals of Apache Kafka, core APIs, partition strategies, and consumer lag mitigation."
    }
  ],
  "extracted_requirements": {
    "core_skills": ["Python", "FastAPI", "Redis", "Kafka", "PostgreSQL"],
    "nice_to_have_skills": ["Docker", "Kubernetes", "AWS"],
    "key_responsibilities": ["Architect high-throughput microservices..."],
    "domain_keywords": ["scalability", "concurrency", "distributed systems"],
    "must_have_projects_or_experience": ["Demonstrated experience designing backend systems."]
  },
  "created_at": "2026-11-29T17:00:00.123456"
}
```

---

### 2. Download Resume Files
- **Download Word Resume**: `GET /api/download/{run_id}/docx`
  - Returns `application/vnd.openxmlformats-officedocument.wordprocessingml.document`.
- **Download PDF Resume**: `GET /api/download/{run_id}/pdf`
  - Returns `application/pdf` (or `404` if PDF converter is not installed).

---

### 3. Run History
- **List All Runs**: `GET /api/runs`
- **Get Run Details**: `GET /api/runs/{run_id}`

---

### 4. Data Management CRUD Endpoints
- **Candidate Profile**:
  - `GET /api/profile`
  - `POST /api/profile`
- **Projects Library**:
  - `GET /api/projects`
  - `POST /api/projects`
  - `PUT /api/projects/{id}`
  - `DELETE /api/projects/{id}`
- **Skills Database**:
  - `GET /api/skills`
  - `POST /api/skills`
  - `PUT /api/skills/{id}`
  - `DELETE /api/skills/{id}`

---

## 🛡️ ATS Formatting Best Practices Applied

The generated Word document strictly follows ATS (Applicant Tracking System) rules:
1. **Clean Hierarchy**: Standard section titles (`PROFESSIONAL SUMMARY`, `TECHNICAL SKILLS`, `FEATURED TECHNICAL PROJECTS`, `EDUCATION & CREDENTIALS`).
2. **Accessible Typography**: Segoe UI / Calibri fonts, standard 9.5pt body with crisp spacing and high-contrast color scheme (Navy/Charcoal).
3. **No Unparseable Elements**: Does not use floating text boxes, multi-column tables, or complex graphic layers that confuse ATS parsers.
4. **Action-Driven Bullets**: Every project bullet point adheres to Google's XYZ formula (*"Accomplished [X] as measured by [Y] by doing [Z]"*).

---

## 📜 License
MIT License. Built for local-first resume tailoring and external workflow integration.
