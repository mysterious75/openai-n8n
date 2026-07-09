from typing import Optional
from datetime import datetime, timezone
from models.lead import Lead, LeadQualification, LeadScore, LeadIntent
from services.openai_service import LLMClient
from utils.logger import AutomationLogger
import json
import time


class LeadQualifierAgent:
    def __init__(self):
        self.openai = LLMClient()

    async def qualify_lead(
        self,
        lead: Lead,
        workflow_logger: AutomationLogger = None,
    ) -> dict:
        log = workflow_logger or AutomationLogger("lead_qualifier", f"run_{int(time.time())}")
        start_time = time.time()

        log.log_step("qualification_started", "running", data={"lead_id": lead.id})

        scoring_prompt = """You are a B2B lead qualification AI. Analyze the lead and return JSON with:
- score: overall lead score (0-100)
- intent: one of [purchase, partnership, demo, support, information, other]
- confidence: your confidence in this assessment (0-1)
- summary: 1-2 sentence summary of the lead
- personalized_reply: a personalized email reply draft
- recommended_action: what to do next
- next_steps: list of concrete next steps
- segments: list of market segments this lead belongs to
- budget_fit: score 0-100 based on budget indicators
- authority: score 0-100 based on decision-making authority signals
- need_urgency: score 0-100 based on expressed need/urgency
- timeline: score 0-100 based on timeline indicators
- engagement: score 0-100 based on message quality/detail
- disqualified_reason: null if qualified, reason if not"""

        lead_context = f"""
Name: {lead.name}
Email: {lead.email}
Company: {lead.company or 'N/A'}
Role: {lead.role or 'N/A'}
Source: {lead.source.value}
Message: {lead.message}
"""

        try:
            result = await self.openai.chat_completion(
                system_prompt=scoring_prompt,
                user_prompt=f"Qualify this lead:\n{lead_context}",
                response_format="json_object",
            )

            data = json.loads(result)

            qualification = LeadQualification(
                lead_id=lead.id,
                score=data.get("score", 50),
                intent=LeadIntent(data.get("intent", "other")),
                confidence=data.get("confidence", 0.5),
                summary=data.get("summary", ""),
                personalized_reply=data.get("personalized_reply", ""),
                recommended_action=data.get("recommended_action", "review"),
                next_steps=data.get("next_steps", []),
                segments=data.get("segments", []),
                disqualified_reason=data.get("disqualified_reason"),
            )

            score = LeadScore(
                total=data.get("score", 50),
                budget_fit=data.get("budget_fit", 50),
                authority=data.get("authority", 50),
                need_urgency=data.get("need_urgency", 50),
                timeline=data.get("timeline", 50),
                engagement=data.get("engagement", 50),
            )

            duration = int((time.time() - start_time) * 1000)
            log.log_completion(
                {"lead_id": lead.id, "score": qualification.score, "intent": qualification.intent.value},
                duration,
            )

            return {
                "qualification": qualification.model_dump(),
                "score": score.model_dump(),
                "lead": lead.model_dump(),
                "duration_ms": duration,
            }

        except Exception as e:
            log.log_error("qualification_failed", str(e), data={"lead_id": lead.id})
            raise

    async def batch_qualify(self, leads: list[Lead]) -> list[dict]:
        results = []
        for lead in leads:
            result = await self.qualify_lead(lead)
            results.append(result)
        return results
