from fastapi import APIRouter, Depends, Request, HTTPException, BackgroundTasks
from models.lead import Lead, LeadSource
from agents.lead_qualifier import LeadQualifierAgent
from agents.support_agent import SupportAgent
from agents.meeting_summarizer import MeetingSummarizerAgent
from models.agent import AgentRequest, AgentType
from services.email_service import EmailService
from services.slack_service import SlackService
from services.sheets_service import SheetsService
from utils.auth import verify_webhook_signature, verify_n8n_request
from utils.logger import get_logger
import json
import uuid
import time

router = APIRouter(prefix="/webhook", tags=["webhooks"])
logger = get_logger(__name__)

lead_qualifier = LeadQualifierAgent()
support_agent = SupportAgent()
meeting_summarizer = MeetingSummarizerAgent()
email_service = EmailService()
slack_service = SlackService()
sheets_service = SheetsService()


@router.post("/lead-form")
async def webhook_lead_form(
    payload: dict,
    background_tasks: BackgroundTasks,
    authenticated: bool = Depends(verify_n8n_request),
):
    lead = Lead(
        name=payload.get("name", "Unknown"),
        email=payload.get("email", "unknown@example.com"),
        phone=payload.get("phone"),
        company=payload.get("company"),
        role=payload.get("role"),
        source=LeadSource.WEBSITE_FORM,
        message=payload.get("message", ""),
        metadata={
            "form_url": payload.get("form_url"),
            "utm_source": payload.get("utm_source"),
            "utm_campaign": payload.get("utm_campaign"),
        },
    )

    result = await lead_qualifier.qualify_lead(lead)

    if result["qualification"]["score"] >= 50:
        background_tasks.add_task(
            _handle_qualified_lead_n8n, lead, result["qualification"]
        )

    return {
        "status": "success",
        "lead_id": lead.id,
        "qualification": result["qualification"],
        "score": result["score"],
    }


@router.post("/support-query")
async def webhook_support_query(
    payload: dict,
    authenticated: bool = Depends(verify_n8n_request),
):
    request = AgentRequest(
        agent_type=AgentType.SUPPORT_AGENT,
        query=payload.get("message", ""),
        context={
            "customer_name": payload.get("name"),
            "customer_email": payload.get("email"),
            "ticket_id": payload.get("ticket_id"),
            "source": payload.get("source", "webhook"),
        },
    )

    response = await support_agent.handle_query(request)

    return {
        "status": "success",
        "session_id": response.session_id,
        "reply": response.answer,
        "intent": response.data.get("intent"),
        "confidence": response.confidence,
    }


@router.post("/meeting-transcript")
async def webhook_meeting_transcript(
    payload: dict,
    authenticated: bool = Depends(verify_n8n_request),
):
    result = await meeting_summarizer.summarize_transcript(
        transcript=payload.get("transcript", ""),
        meeting_title=payload.get("title", "Untitled Meeting"),
        participants=payload.get("participants", []),
        duration_minutes=payload.get("duration", 0),
    )

    return {
        "status": "success",
        "summary": result["summary"],
    }


@router.post("/n8n-callback")
async def webhook_n8n_callback(
    payload: dict,
    authenticated: bool = Depends(verify_n8n_request),
):
    logger.info("n8n callback received", workflow=payload.get("workflow_id"))
    return {
        "status": "acknowledged",
        "received": True,
    }


async def _handle_qualified_lead_n8n(lead: Lead, qualification: dict):
    await email_service.send_template(
        to=lead.email,
        template_name="lead_reply",
        template_data={
            "lead_name": lead.name,
            "personalized_message": qualification.get("personalized_reply", ""),
        },
        subject=f"Thank you, {lead.name}!",
    )

    await sheets_service.add_lead_row(lead.model_dump(), qualification)

    await slack_service.send_message(
        f"Lead qualified: {lead.name} ({lead.company}) - Score: {qualification['score']}"
    )
