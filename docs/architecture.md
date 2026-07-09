# Architecture Overview

## System Architecture

```
┌─────────────┐     ┌──────────┐     ┌─────────────┐
│   TRIGGERS   │     │   n8n    │     │   BACKEND   │
│             │     │          │     │             │
│ • Web Forms │────▶│ • Lead   │────▶│ • FastAPI   │
│ • Email     │     │   Flow   │     │ • OpenAI    │
│ • WhatsApp  │     │ • Support│     │ • Agents    │
│ • Zoom      │     │   Flow   │     │ • Services  │
│ • API       │     │ • Doc    │     │ • Webhooks  │
│   Calls     │     │   Flow   │     │ • Auth      │
│             │     │ • Meeting│     │             │
│             │     │   Flow   │     │             │
│             │     │ • AI     │     │             │
│             │     │   Agent  │     │             │
└─────────────┘     └────┬─────┘     └──────┬──────┘
                         │                  │
                         ▼                  ▼
                  ┌──────────────┐  ┌──────────────┐
                  │  EXTERNAL    │  │  AI LAYER    │
                  │  SERVICES    │  │              │
                  │              │  │ • OpenAI GPT │
                  │ • Gmail      │  │ • Embeddings │
                  │ • Slack      │  │ • Whisper    │
                  │ • Google     │  │ • RAG        │
                  │   Sheets     │  └──────────────┘
                  │ • CRM        │
                  │ • Notion     │
                  │ • Jira       │
                  │ • PostgreSQL │
                  └──────────────┘
```

## Data Flow

### 1. Lead Automation Pipeline
```
Form Submission → n8n Webhook → OpenAI Qualification → Conditional Split
    ├── Qualified → CRM → Email → Slack → Sheets
    └── Not Qualified → Log → Archive
```

### 2. Customer Support Agent
```
Email/WhatsApp → n8n Trigger → OpenAI Intent Classification
    → Urgency Check → OpenAI Draft Reply → Human Approval
    → Send Reply → Log to Sheets → Slack Notification
```

### 3. Document Processing
```
PDF Upload → n8n Webhook → Save File → OpenAI Summarize
    → Extract Key Points → Google Sheets → Email Summary → Slack
```

### 4. Meeting Automation
```
Zoom Transcript → n8n Webhook → OpenAI Summarize
    → Create Notion Page → Create Jira Tasks
    → Email Participants → Slack Summary → Sheets Log
```

### 5. Multi-Agent AI Workflow
```
User Query → n8n Webhook → OpenAI Reasoning → Route by Action
    ├── Email → Send
    ├── CRM → Update
    ├── Search → Web Search
    ├── Report → Generate
    └── Default → General Processing
        → Compile Final Response → Log → Notify
```

## Component Details

### Backend (FastAPI)
- **Port**: 8000
- **Auth**: API Key (X-API-Key header)
- **Endpoints**: RESTful API for all automation operations
- **Agents**: Lead Qualifier, Support Agent, Document Processor, Meeting Summarizer, Orchestrator

### n8n
- **Port**: 5678
- **Workflows**: 5 pre-built importable JSON workflows
- **Credentials**: Environment variable based via n8n credential templates

### OpenAI Integration
- GPT-4o-mini for all AI operations
- Structured JSON output for automated processing
- Embeddings for RAG capabilities
- Streaming support for real-time responses

## Security
- API Key authentication between n8n and backend
- Environment variable based secrets management
- CORS configured for n8n access
- Request logging with trace IDs
- Rate limiting recommended for production
