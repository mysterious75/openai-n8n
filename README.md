# AI Automation MVP — n8n + OpenAI

Production-grade AI automation platform demonstrating **n8n webhook orchestration → FastAPI backend agents → OpenRouter AI (GPT-4/Claude)** with 5 fully functional enterprise workflows, containerized on Docker.

## Architecture

```
Client HTTP POST → n8n Webhook (:5679) → FastAPI Backend (:8000) → OpenRouter AI Agents → JSON Response
```

- n8n receives webhook requests, forwards to backend with API key auth
- Backend agents process data via OpenRouter AI
- Response returns through n8n's `responseMode: lastNode` (waits for AI completion)

## 5 Production Workflows

| # | Workflow | Webhook Path | Backend Endpoint |
|---|----------|-------------|-----------------|
| 1 | **Lead Qualification** — AI lead scoring, intent detection, personalized reply generation | `/webhook/lead-form` | `/webhook/lead-form` |
| 2 | **Customer Support** — AI intent classification, knowledge base query, reply generation | `/webhook/support-query` | `/webhook/support-query` |
| 3 | **Document Processing** — AI document analysis, entity extraction, sentiment detection | `/webhook/document-process` | `/webhook/document-process` |
| 4 | **Meeting Summarizer** — AI transcript summarization, action item extraction | `/webhook/meeting-summarize` | `/webhook/meeting-transcript` |
| 5 | **AI Orchestrator** — Multi-agent routing based on task type | `/webhook/ai-orchestrator` | `/webhook/ai-agent` |

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Orchestration | n8n 2.22.6 |
| Backend | FastAPI (Python 3.12) |
| AI | OpenRouter (free model auto-routing) |
| Database | SQLite (backend) + PostgreSQL 16 + Redis 7 (available) |
| Auth | X-API-Key (webhook signature verification) |
| Containerization | Docker Compose |

## Quick Start

### Prerequisites
- Docker Desktop (Windows/Mac) or Docker Compose (Linux)

### Setup

```bash
# 1. Clone the repository
git clone <repo-url>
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

## Verify the MVP — Step by Step

### Method A: Webhook Test (No Browser Required)

Test all 5 workflows using PowerShell/curl:

```powershell
# 1. Lead Qualification
Invoke-WebRequest -Uri "http://localhost:5679/webhook/lead-form" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"Test User","email":"test@example.com","company":"Acme Corp","phone":"+1-555-1234","message":"Looking for AI automation solutions"}' `
  -TimeoutSec 90

# Expected: 200 OK with JSON containing score, intent, personalized_reply
```

```powershell
# 2. Customer Support
Invoke-WebRequest -Uri "http://localhost:5679/webhook/support-query" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"John","email":"john@test.com","query":"How do I reset my password?","priority":"high"}' `
  -TimeoutSec 90
```

```powershell
# 3. Document Processing
Invoke-WebRequest -Uri "http://localhost:5679/webhook/document-process" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"User","email":"u@test.com","title":"contract.txt","content":"This vendor agreement needs review for compliance."}' `
  -TimeoutSec 90
```

```powershell
# 4. Meeting Summarizer
Invoke-WebRequest -Uri "http://localhost:5679/webhook/meeting-summarize" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"User","email":"u@test.com","meeting_topic":"Sprint Planning","meeting_notes":"Discussed Q3 roadmap and sprint goals."}' `
  -TimeoutSec 90
```

```powershell
# 5. AI Orchestrator
Invoke-WebRequest -Uri "http://localhost:5679/webhook/ai-orchestrator" -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"name":"User","email":"u@test.com","task_type":"lead_qualification","input_data":{"name":"New Lead","email":"lead@test.com","company":"TestCorp","message":"Need AI solutions"}}' `
  -TimeoutSec 90
```

**Expected response format** (all workflows return 200 OK with JSON):
```json
{
  "status": "success",
  "lead_id": "lead_1234567890",
  "qualification": {
    "score": 65,
    "intent": "purchase",
    "confidence": 0.7,
    "summary": "Lead is exploring AI automation...",
    "personalized_reply": "Hi there, thanks for reaching out!..."
  }
}
```

> **Note:** Response takes 30–60s (free OpenRouter model). Each workflow returns AI-generated content.

### Method B: n8n Web UI

1. Open **http://localhost:5679** in your browser
2. Sign in (owner account created on first startup)
3. Navigate to **Workflows** → 5 active workflows visible
4. Click any workflow → visual node editor shows the pipeline
5. Navigate to **Executions** → view successful/failed runs
6. Click an execution → drill into node-level data

![n8n Workflows Dashboard](docs/n8n_workflow_Capture.PNG)
*5 active AI automation workflows in n8n*

![n8n Executions View](docs/n8n_execution_Capture.PNG)
*Successful execution history showing AI qualification pipeline*

### Method C: Backend API Direct

```bash
# Test backend directly (requires X-API-Key header)
curl -X POST http://localhost:8000/webhook/lead-form \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-secret-key" \
  -d '{"name":"Test","email":"t@test.com","company":"C","message":"AI help"}'
```

View API documentation at http://localhost:8000/docs

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Webhook returns "Workflow was started" instead of result | `responseMode` not set to `lastNode` | Re-import workflow via `n8n import:workflow` CLI |
| HTTP Request node fails "Credentials not found" | `authentication` set to `genericCredentialType` with no credential | Set `authentication: "none"` in HTTP Request node |
| "access to env vars denied" | n8n v2 blocks `$env` by default | Add `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` to docker-compose |
| Backend returns "ProcessingResult has no attribute" | Webhook endpoint accessing wrong model field | Fix attribute path in `api/webhook.py` |
| AI returns empty response | Free OpenRouter model rate limit / timeout | Retry after 10s |
| Database permission error (SQLITE_READONLY) | Windows Docker Desktop bind mount issue | Use bind mount instead of named volume for `./n8n/data` |

## Project Structure

```
openai-n8n/
├── backend/
│   ├── agents/              # AI agent implementations
│   │   ├── lead_qualifier.py
│   │   ├── support_agent.py
│   │   ├── document_processor.py
│   │   ├── meeting_summarizer.py
│   │   └── orchestrator.py
│   ├── api/                 # FastAPI route handlers
│   │   └── webhook.py       # 6 webhook endpoints
│   ├── models/              # Pydantic schemas
│   ├── services/            # Email, Slack, Sheets integrations
│   └── utils/               # Auth (API key verification), Logging
├── n8n/
│   ├── data/                # SQLite database (bind mount)
│   ├── workflows/           # 5 importable workflow JSON files
│   └── credentials/         # Credential templates
├── docker-compose.yml       # Full stack: n8n + backend + postgres + redis
└── .env.example             # Environment template
```

## Security Notes

- `.env` is in `.gitignore` — API keys never committed
- Backend webhooks verify `X-API-Key` header before processing
- n8n workflows send API key via header parameters
- OpenRouter API key required in `.env` for AI functionality
- Default `API_SECRET_KEY` and `JWT_SECRET` should be changed for production
- Port 5679 is the **external** port; n8n runs on port **5678** internally (Docker mapping)
