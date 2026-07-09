from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from models.agent import AgentRequest, AgentResponse, AgentType, AgentCapability
from agents.support_agent import SupportAgent
from agents.orchestrator import AgentOrchestrator
from agents.meeting_summarizer import MeetingSummarizerAgent
from services.openai_service import LLMClient
from utils.auth import verify_webhook_signature
from utils.logger import get_logger
from config import get_settings
import json

router = APIRouter(prefix="/agent", tags=["agent"])
support_agent = SupportAgent()
orchestrator = AgentOrchestrator()
meeting_summarizer = MeetingSummarizerAgent()
openai_service = LLMClient()
logger = get_logger(__name__)


@router.post("/chat")
async def agent_chat(
    request: AgentRequest,
    authenticated: bool = Depends(verify_webhook_signature),
) -> AgentResponse:
    if request.agent_type == AgentType.SUPPORT_AGENT:
        return await support_agent.handle_query(request)
    else:
        return await orchestrator.run_multi_agent_workflow(request)


@router.post("/multi-agent")
async def multi_agent_workflow(
    request: AgentRequest,
    authenticated: bool = Depends(verify_webhook_signature),
) -> AgentResponse:
    request.capabilities = [
        AgentCapability.REASONING,
        AgentCapability.API_CALLS,
        AgentCapability.REPORT_GENERATION,
    ]
    return await orchestrator.run_multi_agent_workflow(request)


@router.post("/stream")
async def stream_agent_response(request: AgentRequest):
    return await openai_service.stream_completion(
        system_prompt="You are a helpful AI assistant.",
        user_prompt=request.query,
    )


@router.post("/classify")
async def classify_query(
    request: AgentRequest,
    authenticated: bool = Depends(verify_webhook_signature),
):
    result = await openai_service.classify_intent(request.query, request.context)
    return {"status": "success", "classification": result}


class ModelTestRequest(BaseModel):
    system_prompt: str = "Reply with exactly one word: hello"
    user_prompt: str = "Say hello"


@router.post("/test-model/{model_name}")
async def test_model(
    model_name: str,
    test: ModelTestRequest = None,
):
    """Test a specific model by name (e.g., google/gemma-2-9b-it:free)."""
    result = await openai_service.test_model(model_name)
    return result


@router.get("/test-models")
async def test_all_models():
    """Test all configured free models and return results."""
    settings = get_settings()
    models = ["google/gemma-2-9b-it:free", "microsoft/phi-3.5-mini-128k-instruct:free",
              "mistralai/mistral-7b-instruct:free", "qwen/qwen-2-7b-instruct:free"]
    results = []
    for model in models:
        r = await openai_service.test_model(model)
        results.append(r)
    return {"results": results, "recommended": [r for r in results if r["success"]]}


@router.post("/test-all-tasks/{model_name}")
async def test_model_on_tasks(model_name: str):
    """Test a model on all agent tasks (lead, support, doc, meeting)."""
    tasks = [
        {"name": "lead_qualification", "system": "You are a B2B lead qualification AI. Return JSON with: score (0-100), intent, confidence, summary, recommended_action.", "user": "Name: John, Company: Acme, Role: CTO, Message: Need AI automation, budget $50k"},
        {"name": "intent_classification", "system": "You are an intent classifier. Return JSON with: intent, confidence, urgency, sentiment.", "user": "Your API is returning 500 errors and we're losing customers!"},
        {"name": "document_summary", "system": "You are a document processor. Return JSON with: summary, key_points, action_items.", "user": "Q3: 25% revenue growth, CAC down 15%, need 3 engineers, EU expansion Q4."},
        {"name": "meeting_summary", "system": "You are a meeting summarizer. Return JSON with: summary, decisions, action_items.", "user": "Sprint planning: API v2 in Nov. Alice to draft spec, Bob migration."},
    ]

    results = []
    for task in tasks:
        try:
            r = await openai_service.chat_completion(
                system_prompt=task["system"],
                user_prompt=task["user"],
                model_override=model_name,
            )
            parsed = False
            try:
                json.loads(r)
                parsed = True
            except json.JSONDecodeError:
                pass
            results.append({"task": task["name"], "success": True, "parsed_json": parsed, "response": r[:200]})
        except Exception as e:
            results.append({"task": task["name"], "success": False, "error": str(e)[:150]})

    return {"model": model_name, "results": results}
