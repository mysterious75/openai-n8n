from typing import Optional
from datetime import datetime, timezone
from models.agent import AgentRequest, AgentResponse, WorkflowStep, AgentType, AgentCapability
from agents.lead_qualifier import LeadQualifierAgent
from agents.support_agent import SupportAgent
from agents.document_processor import DocumentProcessorAgent
from agents.meeting_summarizer import MeetingSummarizerAgent
from services.openai_service import LLMClient
from services.email_service import EmailService
from services.slack_service import SlackService
from services.sheets_service import SheetsService
from services.crm_service import CRMService
from utils.logger import AutomationLogger, get_logger
import json
import time
import asyncio
import uuid

logger = get_logger(__name__)


class AgentOrchestrator:
    def __init__(self):
        self.openai = LLMClient()
        self.lead_qualifier = LeadQualifierAgent()
        self.support_agent = SupportAgent()
        self.document_processor = DocumentProcessorAgent()
        self.meeting_summarizer = MeetingSummarizerAgent()
        self.email = EmailService()
        self.slack = SlackService()
        self.sheets = SheetsService()
        self.crm = CRMService()

    async def run_multi_agent_workflow(
        self,
        request: AgentRequest,
    ) -> AgentResponse:
        session_id = request.session_id
        log = AutomationLogger("orchestrator", session_id)
        start_time = time.time()
        steps = []

        log.log_step("workflow_started", "running", data={
            "agent_type": request.agent_type.value,
            "capabilities": [c.value for c in request.capabilities],
        })

        if AgentCapability.REASONING in request.capabilities:
            steps.append(WorkflowStep(
                step_id="reasoning",
                agent=request.agent_type,
                action="Analyzing query with AI reasoning",
                status="running",
                started_at=datetime.now(timezone.utc).isoformat(),
            ))

            reasoning = await self.openai.chat_completion(
                system_prompt="You are a reasoning AI. Break down the problem and plan the solution.",
                user_prompt=f"Analyze this request:\n{request.query}\n\nContext: {json.dumps(request.context)}",
            )

            steps[-1].status = "completed"
            steps[-1].output_data = {"reasoning": reasoning}
            steps[-1].completed_at = datetime.now(timezone.utc).isoformat()

        parallel_results = {}

        if AgentCapability.API_CALLS in request.capabilities:
            steps.append(WorkflowStep(
                step_id="api_calls",
                agent=request.agent_type,
                action="Executing API integrations",
                status="running",
            ))

            api_tasks = []
            if "email" in str(request.context.get("actions", [])):
                api_tasks.append(self._send_email_task(request))
            if "crm" in str(request.context.get("actions", [])):
                api_tasks.append(self._update_crm_task(request))
            if "slack" in str(request.context.get("actions", [])):
                api_tasks.append(self._notify_slack_task(request))
            if "sheets" in str(request.context.get("actions", [])):
                api_tasks.append(self._update_sheets_task(request))

            if api_tasks:
                results = await asyncio.gather(*api_tasks, return_exceptions=True)
                for i, api_action in enumerate(["email", "crm", "slack", "sheets"][:len(api_tasks)]):
                    if not isinstance(results[i], Exception):
                        parallel_results[api_action] = results[i]

            steps[-1].status = "completed"
            steps[-1].output_data = parallel_results
            steps[-1].completed_at = datetime.now(timezone.utc).isoformat()

        if AgentCapability.REPORT_GENERATION in request.capabilities:
            steps.append(WorkflowStep(
                step_id="report_generation",
                agent=request.agent_type,
                action="Generating report",
                status="running",
            ))

            report = await self.openai.chat_completion(
                system_prompt="Generate a comprehensive report based on the available data.",
                user_prompt=f"Generate report for:\nQuery: {request.query}\nContext: {json.dumps(request.context)}\nData: {json.dumps(parallel_results)}",
            )

            steps[-1].status = "completed"
            steps[-1].output_data = {"report": report}
            steps[-1].completed_at = datetime.now(timezone.utc).isoformat()

        duration = int((time.time() - start_time) * 1000)
        log.log_completion({"session_id": session_id, "steps": len(steps)}, duration)

        return AgentResponse(
            session_id=session_id,
            agent_type=request.agent_type,
            answer=f"Workflow completed in {duration}ms with {len(steps)} steps.",
            confidence=0.95,
            steps=steps,
            data=parallel_results,
            follow_up_actions=[],
            duration_ms=duration,
            tokens_used=0,
        )

    async def _send_email_task(self, request: AgentRequest):
        return await self.email.send_email(
            to=request.context.get("email_to", ""),
            subject=request.context.get("email_subject", "AI Automation Update"),
            body=request.query,
        )

    async def _update_crm_task(self, request: AgentRequest):
        return await self.crm.create_contact(
            lead_data={"name": request.context.get("name", ""), "email": request.context.get("email", "")},
        )

    async def _notify_slack_task(self, request: AgentRequest):
        return await self.slack.send_message(
            text=f"*AI Agent Update*\n{request.query[:500]}",
        )

    async def _update_sheets_task(self, request: AgentRequest):
        return await self.sheets.append_row(
            range_name="Sheet1!A:E",
            values=[[
                request.session_id,
                request.agent_type.value,
                request.query[:100],
                datetime.now(timezone.utc).isoformat(),
                "completed",
            ]],
        )
