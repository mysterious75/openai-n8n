# AI Automation Hub — n8n + OpenAI

Production-grade AI automation platform with **5 fully functional enterprise workflows** orchestrated through n8n, powered by a FastAPI backend with OpenRouter AI agents, fully containerized on Docker.

---

## Architecture

```
Client HTTP POST → n8n Webhook (:5679) → FastAPI Backend (:8000) → OpenRouter AI → JSON Response
```

- n8n receives webhook requests and forwards to the backend with API key authentication
- Backend AI agents process and enrich data via OpenRouter (GPT-4/Claude/Llama)
- Response flows back through n8n's `responseMode: lastNode` — waits for AI completion before replying

---

## 5 Production Workflows

| # | Workflow | Webhook Path | Backend Endpoint |
|---|----------|-------------|-----------------|
| 1 | **Lead Qualification** — Lead scoring, intent detection, personalized reply generation | `/webhook/lead-form` | `/webhook/lead-form` |
| 2 | **Customer Support** — Intent classification, knowledge base query, reply generation | `/webhook/support-query` | `/webhook/support-query` |
| 3 | **Document Processing** — AI analysis, entity extraction, sentiment detection | `/webhook/document-process` | `/webhook/document-process` |
| 4 | **Meeting Summarizer** — Transcript summarization, action item extraction | `/webhook/meeting-summarize` | `/webhook/meeting-transcript` |
| 5 | **AI Orchestrator** — Multi-agent routing based on task type | `/webhook/ai-orchestrator` | `/webhook/ai-agent` |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Orchestration | n8n 2.22.6 |
| Backend | FastAPI (Python 3.12) |
| AI | OpenRouter (auto-routes to GPT-4, Claude, Llama, etc.) |
| Database | SQLite (default) / PostgreSQL 16 + Redis 7 (available) |
| Auth | X-API-Key webhook verification |
| Infrastructure | Docker Compose |

---

## Quick Start

### Prerequisites

**Option A — Docker (Recommended):**
- Docker Desktop (Windows/Mac) or Docker Compose (Linux)
- Git

**Option B — Manual (No Docker):**
- Python 3.12+
- Node.js 20+ & npm
- `npm install -g n8n`
- Redis 7+

---

### Option A: Docker Setup (Recommended)

```bash
# 1. Clone the repository
git clone https://github.com/mysterious75/openai-n8n.git
cd openai-n8n

# 2. Configure environment
cp .env.example .env
# Edit .env — set your OPENROUTER_API_KEY

# 3. Start all services
docker-compose up -d

# 4. Wait for backend health check (~30s)
#    Then n8n starts automatically

# 5. Access services
#    n8n UI:     http://localhost:5679 (external port, maps to internal :5678)
#    Backend:    http://localhost:8000
#    API Docs:   http://localhost:8000/docs
```

**What Docker Compose starts:**

| Container | Service | Port Mapping | Purpose |
|-----------|---------|-------------|---------|
| `ai-automation-n8n` | n8n 2.22.6 | `5679` → `5678` | Webhook orchestration |
| `ai-automation-backend` | FastAPI | `8000` | Python AI agents |
| `ai-automation-db` | PostgreSQL 16 | `5432` | Persistent storage |
| `ai-automation-redis` | Redis 7 | `6379` | Caching and queue |

All containers share a `ai-automation-network` bridge. n8n reaches the backend via `http://backend:8000` (Docker DNS).

---

### Option B: Manual Setup (No Docker)

```bash
# 1. Clone the repository
git clone https://github.com/mysterious75/openai-n8n.git
cd openai-n8n

# 2. Backend setup
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
cd backend
pip install -r requirements.txt
cp ../.env.example .env
# Edit .env — set your OPENROUTER_API_KEY

# 3. Start backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# 4. n8n setup (new terminal)
npm install -g n8n
n8n start --port=5678

# 5. Import workflows into n8n
n8n import:workflow --input=../n8n/workflows/lead-automation.json
n8n import:workflow --input=../n8n/workflows/customer-support.json
n8n import:workflow --input=../n8n/workflows/document-automation.json
n8n import:workflow --input=../n8n/workflows/meeting-automation.json
n8n import:workflow --input=../n8n/workflows/ai-agent-workflow.json

# 6. Activate workflows
n8n publish:workflow --id=<workflow-id>

# 7. Access services
#    n8n UI:     http://localhost:5678
#    Backend:    http://localhost:8000
#    API Docs:   http://localhost:8000/docs
```

**Important notes for manual setup:**
- Backend URL in n8n workflows is `http://backend:8000` (Docker hostname). Change to `http://localhost:8000` in each HTTP Request node for local use.
- Set `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` before starting n8n for `$env` access:

```bash
# Windows PowerShell
$env:N8N_BLOCK_ENV_ACCESS_IN_NODE="false"
n8n start --port=5678

# Linux / Mac
N8N_BLOCK_ENV_ACCESS_IN_NODE=false n8n start --port=5678
```

---

## Verify the MVP

### Method A: Webhook Test (No Browser)

```powershell
# 1. Lead Qualification
Invoke-WebRequest -Uri "http://localhost:5679/webhook/lead-form" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"Test User","email":"test@example.com","company":"Acme Corp","phone":"+1-555-1234","message":"Looking for AI automation solutions"}' `
  -TimeoutSec 90

# 2. Customer Support
Invoke-WebRequest -Uri "http://localhost:5679/webhook/support-query" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"John","email":"john@test.com","query":"How do I reset my password?","priority":"high"}' `
  -TimeoutSec 90

# 3. Document Processing
Invoke-WebRequest -Uri "http://localhost:5679/webhook/document-process" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"User","email":"u@test.com","title":"contract.txt","content":"This vendor agreement needs review for compliance."}' `
  -TimeoutSec 90

# 4. Meeting Summarizer
Invoke-WebRequest -Uri "http://localhost:5679/webhook/meeting-summarize" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"User","email":"u@test.com","meeting_topic":"Sprint Planning","meeting_notes":"Discussed Q3 roadmap and sprint goals."}' `
  -TimeoutSec 90

# 5. AI Orchestrator
Invoke-WebRequest -Uri "http://localhost:5679/webhook/ai-orchestrator" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"User","email":"u@test.com","task_type":"lead_qualification","input_data":{"name":"New Lead","email":"lead@test.com","company":"TestCorp","message":"Need AI solutions"}}' `
  -TimeoutSec 90
```

**Expected response** (all workflows return 200 OK):

```json
{
  "status": "success",
  "lead_id": "lead_1234567890",
  "qualification": {
    "score": 65,
    "intent": "purchase",
    "confidence": 0.7,
    "summary": "Lead is exploring AI automation solutions...",
    "personalized_reply": "Hi there, thanks for reaching out!..."
  }
}
```

Response time is typically 30–60 seconds (free OpenRouter model). Each workflow returns AI-generated content.

---

### Method B: n8n Web UI

1. Open **http://localhost:5679** in your browser
2. Sign in with your owner account (created on first startup)
3. Navigate to **Workflows** — 5 active workflows are visible
4. Click any workflow to view the visual node editor
5. Navigate to **Executions** to view run history
6. Click an execution to drill into node-level data

![n8n Workflows Dashboard](docs/n8n_workflow_Capture.PNG)
*5 active AI automation workflows in n8n*

![n8n Executions View](docs/n8n_execution_Capture.PNG)
*Successful execution history showing the AI qualification pipeline*

---

### Method C: Backend API Direct

```bash
curl -X POST http://localhost:8000/webhook/lead-form \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-secret-key" \
  -d '{"name":"Test","email":"t@test.com","company":"C","message":"AI help"}'
```

API documentation is available at **http://localhost:8000/docs** (Swagger UI).

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Webhook returns "Workflow was started" instead of result | `responseMode` not set to `lastNode` | Re-import workflow via `n8n import:workflow` |
| HTTP Request node: "Credentials not found" | `authentication` set to `genericCredentialType` without a credential | Change to `authentication: "none"` in the HTTP Request node |
| Expression error: "access to env vars denied" | n8n v2 blocks `$env` in expressions by default | Set `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` |
| Backend 500: "ProcessingResult has no attribute" | Webhook endpoint references a missing model field | Correct the attribute path in `api/webhook.py` |
| AI returns empty response | Free OpenRouter model rate limit or timeout | Retry after a few seconds |
| `SQLITE_READONLY` database error | Bind mount permissions issue on Windows Docker Desktop | Use a bind mount instead of a named volume for `./n8n/data` |

---

## Project Structure

```
openai-n8n/
├── backend/
│   ├── agents/               # AI agent implementations
│   │   ├── lead_qualifier.py
│   │   ├── support_agent.py
│   │   ├── document_processor.py
│   │   ├── meeting_summarizer.py
│   │   └── orchestrator.py
│   ├── api/                  # FastAPI route handlers
│   │   └── webhook.py        # 6 webhook endpoints
│   ├── models/               # Pydantic schemas
│   ├── services/             # Email, Slack, Sheets integrations
│   └── utils/                # Auth, logging utilities
├── n8n/
│   ├── data/                 # SQLite database (bind mount)
│   ├── workflows/            # 5 importable workflow JSON files
│   └── credentials/          # Credential templates
├── docs/                     # Screenshots and documentation
├── docker-compose.yml        # Full stack orchestration
└── .env.example              # Environment configuration template
```

---

## Security Notes

- `.env` is listed in `.gitignore` — API keys are never committed to version control
- All backend webhook endpoints verify the `X-API-Key` header before processing requests
- n8n workflows transmit the API key securely through HTTP header parameters
- An OpenRouter (or OpenAI) API key is required in `.env` for AI functionality
- Default credentials (`API_SECRET_KEY`, `JWT_SECRET`) should be changed before production use
- Port `5679` is the external Docker mapping; n8n runs internally on port `5678`
