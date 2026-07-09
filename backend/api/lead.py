from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from models.lead import Lead, LeadQualification
from agents.lead_qualifier import LeadQualifierAgent
from services.email_service import EmailService
from services.slack_service import SlackService
from services.sheets_service import SheetsService
from services.crm_service import CRMService
from utils.auth import verify_webhook_signature
from utils.logger import AutomationLogger
import time
import uuid

router = APIRouter(prefix="/leads", tags=["leads"])
lead_qualifier = LeadQualifierAgent()
email_service = EmailService()
slack_service = SlackService()
sheets_service = SheetsService()
crm_service = CRMService()


@router.post("/qualify")
async def qualify_lead(
    lead: Lead,
    background_tasks: BackgroundTasks,
    authenticated: bool = Depends(verify_webhook_signature),
):
    workflow_logger = AutomationLogger("lead_qualification", f"run_{int(time.time())}_{uuid.uuid4().hex[:8]}")

    workflow_logger.log_step("lead_received", "running", data={
        "name": lead.name,
        "email": lead.email,
        "source": lead.source.value,
    })

    result = await lead_qualifier.qualify_lead(lead, workflow_logger)

    if result["qualification"]["score"] >= 60:
        background_tasks.add_task(
            _process_qualified_lead, lead, result["qualification"], result["score"]
        )

    return {
        "status": "success",
        "lead_id": lead.id,
        "qualification": result["qualification"],
        "scores": result["score"],
        "duration_ms": result["duration_ms"],
    }


@router.post("/batch-qualify")
async def batch_qualify_leads(
    leads: list[Lead],
    authenticated: bool = Depends(verify_webhook_signature),
):
    results = await lead_qualifier.batch_qualify(leads)
    return {
        "status": "success",
        "total": len(results),
        "results": results,
    }


async def _process_qualified_lead(lead: Lead, qualification: dict, score: dict):
    logger = AutomationLogger("lead_processing", f"bg_{int(time.time())}")
    logger.log_step("background_processing", "running", data={"lead_id": lead.id})

    await email_service.send_template(
        to=lead.email,
        template_name="lead_reply",
        template_data={
            "lead_name": lead.name,
            "personalized_message": qualification.get("personalized_reply", ""),
        },
        subject=f"Thank you for reaching out, {lead.name}!",
    )

    await slack_service.send_lead_notification(lead.model_dump(), qualification)

    await sheets_service.add_lead_row(lead.model_dump(), qualification)

    await crm_service.create_contact(lead.model_dump(), qualification)

    logger.log_completion({"lead_id": lead.id, "actions": ["email", "slack", "sheets", "crm"]}, 0)
