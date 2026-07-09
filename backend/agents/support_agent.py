from typing import Optional
from datetime import datetime, timezone
from models.agent import AgentRequest, AgentResponse, WorkflowStep, AgentType, AgentCapability
from services.openai_service import LLMClient, ConversationMemory
from services.email_service import EmailService
from utils.logger import AutomationLogger
import json
import time


class SupportAgent:
    def __init__(self):
        self.openai = LLMClient()
        self.email = EmailService()
        self.memory = ConversationMemory()

    async def handle_query(
        self,
        request: AgentRequest,
        knowledge_base: Optional[list[str]] = None,
        workflow_logger: AutomationLogger = None,
    ) -> AgentResponse:
        log = workflow_logger or AutomationLogger("support_agent", request.session_id)
        start_time = time.time()
        steps = []

        log.log_step("query_received", "running", data={"query": request.query[:100]})

        steps.append(WorkflowStep(
            step_id="intent_analysis",
            agent=AgentType.SUPPORT_AGENT,
            action="Analyzing intent and sentiment",
            status="running",
            input_data={"query": request.query},
        ))

        intent_result = await self.openai.classify_intent(
            request.query, request.context
        )
        intent_data = json.loads(intent_result) if isinstance(intent_result, str) else intent_result

        steps[-1].status = "completed"
        steps[-1].output_data = intent_data
        steps[-1].completed_at = datetime.now(timezone.utc).isoformat()

        self.memory.add_message(
            request.session_id, "user", request.query, {"intent": intent_data}
        )

        steps.append(WorkflowStep(
            step_id="kb_search",
            agent=AgentType.SUPPORT_AGENT,
            action="Searching knowledge base",
            status="running",
        ))

        kb_context = ""
        if knowledge_base:
            kb_context = "\n\nKnowledge Base:\n" + "\n".join(knowledge_base[:5])

        steps[-1].status = "completed"
        steps[-1].completed_at = datetime.now(timezone.utc).isoformat()

        steps.append(WorkflowStep(
            step_id="response_generation",
            agent=AgentType.SUPPORT_AGENT,
            action="Generating response",
            status="running",
        ))

        history = self.memory.get_history(request.session_id)
        history_context = ""
        if len(history) > 1:
            history_context = "\nConversation History:\n"
            for msg in history[-5:-1]:
                history_context += f"{msg['role']}: {msg['content']}\n"

        system_prompt = """You are an intelligent customer support AI. Be helpful, accurate, and concise.
If you don't know something, say so clearly. For technical issues, provide step-by-step troubleshooting.
Always maintain a professional and friendly tone. If the issue requires human intervention, flag it."""

        user_prompt = f"""Customer Query: {request.query}

Context: {json.dumps(request.context)}
Intent: {intent_data.get('intent', 'unknown')}
Urgency: {intent_data.get('urgency', 'medium')}{history_context}{kb_context}"""

        response_text = await self.openai.chat_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

        steps[-1].status = "completed"
        steps[-1].output_data = {"response_length": len(response_text)}
        steps[-1].completed_at = datetime.now(timezone.utc).isoformat()

        self.memory.add_message(request.session_id, "assistant", response_text)

        duration = int((time.time() - start_time) * 1000)
        log.log_completion({"session_id": request.session_id, "response_length": len(response_text)}, duration)

        return AgentResponse(
            session_id=request.session_id,
            agent_type=AgentType.SUPPORT_AGENT,
            answer=response_text,
            confidence=intent_data.get("confidence", 0.5),
            steps=steps,
            data={
                "intent": intent_data,
                "history_length": len(history),
            },
            follow_up_actions=self._get_follow_ups(intent_data),
            duration_ms=duration,
            tokens_used=0,
        )

    def _get_follow_ups(self, intent_data: dict) -> list[str]:
        actions = []
        intent = intent_data.get("intent", "")
        if intent == "support":
            actions.append("Offer additional troubleshooting steps")
        elif intent == "purchase":
            actions.append("Forward to sales team")
        elif intent == "information":
            actions.append("Send related documentation")
        return actions
