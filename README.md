# AI Automation Hub — OpenAI + n8n

Production-grade AI-powered automation platform demonstrating **OpenAI API + n8n + FastAPI + Multi-Agent** orchestration for enterprise workflows.

## Architecture

```
Triggers → n8n (orchestration) → FastAPI Backend (agents) → OpenAI (reasoning) → External Services
```

## 5 Production Workflows

### 1. Lead Automation Pipeline
```
Website Form → n8n → OpenAI Qualification → CRM → Email → Slack → Google Sheets
```
- AI lead scoring & intent detection
- Personalized email generation
- Multi-channel notification
- CRM integration

### 2. Customer Support Agent
```
Gmail/WhatsApp → n8n → OpenAI Intent → Draft Reply → Human Approval → Send
```
- Email trigger monitoring
- Intent classification & urgency detection
- Knowledge base search
- Human-in-the-loop approval

### 3. Document Automation
```
PDF Upload → n8n → OpenAI Summarize → Key Points → Email → Sheets → Slack
```
- Document processing & summarization
- Entity extraction
- Automated distribution

### 4. Meeting Automation
```
Zoom Transcript → n8n → OpenAI Summary → Notion → Jira → Email → Slack
```
- AI transcript summarization
- Action item extraction
- Task creation (Notion/Jira)
- Participant notification

### 5. Multi-Agent AI Workflow
```
User Query → OpenAI Reasoning → Route → {Email, CRM, Search, Report} → Compile → Log
```
- Dynamic task planning
- Multi-step execution
- Tool selection & API calls
- Report generation

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Orchestration | n8n |
| Backend | FastAPI (Python 3.12) |
| AI | OpenAI GPT-4o-mini |
| Database | PostgreSQL 16 + Redis 7 |
| Auth | API Key + JWT |
| Logging | Structlog |
| Deployment | Docker Compose |

## Quick Start

```bash
git clone <repo>
cd ai-automation-n8n
cp .env.example .env
# Edit .env with your OpenAI API key
docker-compose up -d
```

- Backend: http://localhost:8000
- n8n: http://localhost:5678
- API Docs: http://localhost:8000/docs

## API Overview

| Endpoint | Description |
|----------|-------------|
| `POST /leads/qualify` | AI lead qualification |
| `POST /agent/chat` | AI agent chat |
| `POST /agent/multi-agent` | Multi-step workflow |
| `POST /documents/process` | Document AI processing |
| `POST /webhook/lead-form` | n8n lead webhook |
| `POST /webhook/support-query` | n8n support webhook |

## Project Structure

```
openai-n8n/
├── backend/
│   ├── agents/          # AI agent implementations
│   │   ├── lead_qualifier.py
│   │   ├── support_agent.py
│   │   ├── document_processor.py
│   │   ├── meeting_summarizer.py
│   │   └── orchestrator.py
│   ├── api/             # FastAPI endpoints
│   │   ├── lead.py, agent.py, document.py, webhook.py
│   ├── services/        # OpenAI, Email, Slack, CRM, Sheets
│   ├── models/          # Pydantic models
│   └── utils/           # Auth, Logging
├── n8n/
│   ├── workflows/       # 5 importable n8n workflows
│   └── credentials/     # Credential templates
├── docs/                # Architecture & Setup guides
└── docker-compose.yml   # Full stack deployment
```

## Job Fit Assessment

| Requirement | Evidence |
|-------------|----------|
| ✅ n8n | 5 production workflows with multi-step orchestration |
| ✅ OpenAI API | GPT-4o-mini integration, structured JSON, embeddings |
| ✅ Python | FastAPI backend with async agents |
| ✅ REST APIs | Full RESTful API design |
| ✅ Webhooks | Bidirectional n8n ↔ Backend webhooks |
| ✅ AI Automation | Multi-agent orchestrator, RAG, intent classification |
| ✅ API Integrations | Gmail, Slack, Sheets, CRM, Notion, Jira, Zoom |
