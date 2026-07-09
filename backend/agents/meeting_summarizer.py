from typing import Optional
from datetime import datetime, timezone
from models.agent import AgentRequest, AgentResponse, WorkflowStep, AgentType
from services.openai_service import LLMClient
from utils.logger import AutomationLogger
import json
import time


class MeetingSummarizerAgent:
    def __init__(self):
        self.openai = LLMClient()

    async def summarize_transcript(
        self,
        transcript: str,
        meeting_title: str = "Untitled Meeting",
        participants: list[str] = None,
        duration_minutes: int = 0,
        workflow_logger: AutomationLogger = None,
    ) -> dict:
        log = workflow_logger or AutomationLogger("meeting_summarizer", f"meeting_{int(time.time())}")
        start_time = time.time()

        log.log_step("summarization_started", "running", data={"meeting": meeting_title})

        system_prompt = """You are a meeting summarization AI. Analyze the transcript and return JSON with:
- title: meeting title
- date: detected date or "unknown"
- duration_minutes: meeting duration
- participants: list of detected participants
- summary: 3-5 sentence executive summary
- key_discussions: list of main discussion points with details
- decisions: list of decisions made
- action_items: list of {owner, task, deadline} objects
- follow_up: list of follow-up items
- key_quotes: list of important quotes
- sentiment: overall meeting sentiment
- next_meeting: suggested next meeting topic if any"""

        participants_str = f"\nParticipants: {', '.join(participants) if participants else 'Not specified'}"
        duration_str = f"\nDuration: {duration_minutes} minutes" if duration_minutes else ""

        try:
            preview = transcript[:20000]
            result = await self.openai.chat_completion(
                system_prompt=system_prompt,
                user_prompt=f"Summarize this meeting transcript:\nTitle: {meeting_title}{participants_str}{duration_str}\n\nTranscript:\n{preview}",
                response_format="json_object",
            )

            data = json.loads(result)
            duration = int((time.time() - start_time) * 1000)

            log.log_completion(
                {"meeting": meeting_title, "action_items": len(data.get("action_items", []))},
                duration,
            )

            return {
                "meeting_title": meeting_title,
                "summary": data,
                "duration_ms": duration,
            }

        except Exception as e:
            log.log_error("summarization_failed", str(e))
            raise

    async def extract_action_items(self, transcript: str) -> list[dict]:
        system_prompt = """Extract all action items from this transcript. Return JSON with:
- action_items: list of {task, owner, deadline, priority, status}"""

        result = await self.openai.chat_completion(
            system_prompt=system_prompt,
            user_prompt=f"Extract action items from:\n\n{transcript[:15000]}",
            response_format="json_object",
        )
        data = json.loads(result)
        return data.get("action_items", [])

    async def generate_minutes(self, transcript: str, template: str = "formal") -> str:
        templates = {
            "formal": "Generate formal meeting minutes with: attendees, agenda, discussion summary, decisions, action items, next meeting.",
            "bullet": "Generate meeting notes in bullet-point format covering: key points, decisions, action items.",
            "brief": "Generate a brief 3-4 sentence meeting summary focusing on decisions and action items only.",
        }

        prompt = templates.get(template, templates["formal"])
        system_prompt = f"You are a meeting minutes generator. {prompt}"

        return await self.openai.chat_completion(
            system_prompt=system_prompt,
            user_prompt=f"Generate minutes from:\n\n{transcript[:15000]}",
        )
