# Setup Guide

## Prerequisites
- Docker & Docker Compose
- OpenAI API key
- (Optional) Gmail SMTP credentials
- (Optional) Slack bot token

## Quick Start

### 1. Clone & Configure
```bash
git clone <repo-url>
cd ai-automation-n8n
cp .env.example .env
```

### 2. Set Environment Variables
Edit `.env` with your credentials:
```env
OPENAI_API_KEY=sk-your-key
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SLACK_BOT_TOKEN=xoxb-your-token
```

### 3. Start with Docker
```bash
docker-compose up -d
```

This starts:
- Backend (FastAPI): http://localhost:8000
- n8n: http://localhost:5678
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### 4. Import n8n Workflows
1. Open http://localhost:5678
2. Create account (first run)
3. Go to Settings → Credentials → Add credential from `n8n/credentials/example-credentials.json`
4. Go to Workflows → Import from File
5. Import each workflow from `n8n/workflows/`
6. Update credential bindings for each node
7. Activate workflows

### 5. Test the System
```bash
# Health check
curl http://localhost:8000/health

# Test lead qualification
curl -X POST http://localhost:8000/leads/qualify \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-key" \
  -d '{
    "name": "Test User",
    "email": "test@example.com",
    "company": "Tech Corp",
    "message": "We need enterprise automation solution"
  }'
```

## Manual Setup (Without Docker)

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env .
uvicorn main:app --reload
```

### n8n
```bash
npm install -g n8n
export WEBHOOK_URL=http://localhost:5678/
n8n start
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Health check |
| POST | /leads/qualify | Qualify a single lead |
| POST | /leads/batch-qualify | Batch qualify leads |
| POST | /agent/chat | Chat with AI agent |
| POST | /agent/multi-agent | Multi-agent workflow |
| POST | /agent/classify | Classify intent/sentiment |
| POST | /documents/process | Process and summarize document |
| POST | /documents/compare | Compare multiple documents |
| POST | /webhook/lead-form | n8n lead form webhook |
| POST | /webhook/support-query | n8n support webhook |
| POST | /webhook/meeting-transcript | Meeting transcript webhook |

## Environment Variables
See `.env.example` for full list of configurable variables.

Key variables:
- `OPENAI_API_KEY` - Required
- `API_SECRET_KEY` - Required (used for auth)
- `SMTP_*` - For email features
- `SLACK_BOT_TOKEN` - For Slack notifications
- `GOOGLE_SHEET_ID` - For Google Sheets logging
- `N8N_WEBHOOK_BASE_URL` - For n8n callbacks
