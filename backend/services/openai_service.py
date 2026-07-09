from openai import AsyncOpenAI
from typing import Optional, Literal
from datetime import datetime, timezone
from config import get_settings
from utils.logger import get_logger
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import openai
import json

logger = get_logger(__name__)


def extract_json(text: str) -> dict:
    """Extract JSON from model response, handling markdown code blocks."""
    if not text:
        return {}
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    import re
    patterns = [
        r"```json\s*([\s\S]*?)\s*```",
        r"```\s*([\s\S]*?)\s*```",
        r"\{[\s\S]*\}",
    ]
    for pat in patterns:
        match = re.search(pat, text)
        if match:
            candidate = match.group(1) if match.lastindex else match.group(0)
            try:
                return json.loads(candidate.strip())
            except json.JSONDecodeError:
                continue
    return {"raw": text[:500]}


class LLMClient:
    """Unified client supporting OpenAI + OpenRouter (OpenAI-compatible)."""

    def __init__(self):
        settings = get_settings()
        self.provider = settings.LLM_PROVIDER
        self.temperature = settings.OPENAI_TEMPERATURE
        self.max_tokens = settings.OPENAI_MAX_TOKENS

        if self.provider == "openrouter":
            api_key = settings.OPENROUTER_API_KEY or settings.OPENAI_API_KEY
            base_url = settings.OPENROUTER_BASE_URL
            self.model = settings.OPENROUTER_MODEL
            self.fallback_models = [
                m.strip() for m in settings.OPENROUTER_FALLBACK_MODELS.split(",") if m.strip()
            ]
        else:
            api_key = settings.OPENAI_API_KEY
            base_url = None
            self.model = settings.OPENAI_MODEL
            self.fallback_models = []

        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self._current_model = self.model
        logger.info("LLM initialized", provider=self.provider, model=self._current_model)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(
            (openai.RateLimitError, openai.APITimeoutError, openai.InternalServerError, openai.APIError)
        ),
    )
    async def chat_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: Optional[Literal["text", "json_object"]] = "text",
        temperature: Optional[float] = None,
        model_override: Optional[str] = None,
    ) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        model = model_override or self._current_model

        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": self.max_tokens,
        }

        if response_format == "json_object" and self.provider == "openai":
            kwargs["response_format"] = {"type": "json_object"}

        extra_headers = {}
        if self.provider == "openrouter":
            extra_headers = {
                "HTTP-Referer": "https://github.com/mysterious75/openai-n8n",
                "X-Title": "AI Automation Hub",
            }

        try:
            response = await self.client.chat.completions.create(
                **kwargs, extra_headers=extra_headers or None
            )
            return response.choices[0].message.content
        except openai.APIError as e:
            if self.fallback_models and model != self.fallback_models[0]:
                logger.warning("Model failed, trying fallback", model=model, error=str(e))
                for fb_model in self.fallback_models:
                    try:
                        kwargs["model"] = fb_model
                        if response_format == "json_object":
                            kwargs.pop("response_format", None)
                        response = await self.client.chat.completions.create(
                            **kwargs, extra_headers=extra_headers or None
                        )
                        self._current_model = fb_model
                        logger.info("Fallback model worked", model=fb_model)
                        return response.choices[0].message.content
                    except Exception:
                        continue
            raise

    async def stream_completion(self, system_prompt: str, user_prompt: str):
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        extra_headers = {}
        if self.provider == "openrouter":
            extra_headers = {
                "HTTP-Referer": "https://github.com/mysterious75/openai-n8n",
                "X-Title": "AI Automation Hub",
            }

        stream = await self.client.chat.completions.create(
            model=self._current_model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            stream=True,
            extra_headers=extra_headers or None,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def classify_intent(self, message: str, context: dict = None) -> dict:
        system_prompt = """You are an intent classification AI. Analyze the message and return JSON with:
- intent: one of [purchase, partnership, demo, support, information, other]
- confidence: float 0-1
- urgency: one of [low, medium, high, critical]
- category: brief category label
- sentiment: one of [positive, neutral, negative]"""

        context_str = f"\nContext: {context}" if context else ""
        result = await self.chat_completion(
            system_prompt=system_prompt,
            user_prompt=f"Classify this message:\n{message}{context_str}",
            response_format="json_object" if self.provider == "openai" else "text",
        )
        return extract_json(result) if isinstance(result, str) else result

    async def generate_embedding(self, text: str) -> list[float]:
        response = await self.client.embeddings.create(
            model="text-embedding-3-small",
            input=text,
        )
        return response.data[0].embedding

    async def analyze_sentiment(self, text: str) -> dict:
        system_prompt = """Analyze the sentiment of the text. Return JSON with:
- sentiment: one of [positive, neutral, negative, mixed]
- score: float -1 to 1
- emotions: list of detected emotions
- key_phrases: list of impactful phrases"""

        result = await self.chat_completion(
            system_prompt=system_prompt,
            user_prompt=f"Analyze this text:\n{text}",
            response_format="json_object" if self.provider == "openai" else "text",
        )
        return extract_json(result) if isinstance(result, str) else result

    async def test_model(self, model_name: str) -> dict:
        """Test a specific model with a simple prompt. Returns success/failure."""
        try:
            start = datetime.now(timezone.utc)
            response = await self.chat_completion(
                system_prompt="Reply with exactly one word: hello",
                user_prompt="Say hello",
                model_override=model_name,
            )
            duration = (datetime.now(timezone.utc) - start).total_seconds()
            return {
                "model": model_name,
                "success": True,
                "response": response[:100],
                "duration_s": round(duration, 2),
            }
        except Exception as e:
            return {
                "model": model_name,
                "success": False,
                "error": str(e)[:200],
                "duration_s": 0,
            }


class ConversationMemory:
    def __init__(self, max_history: int = 20):
        self.max_history = max_history
        self.sessions: dict[str, list[dict]] = {}

    def add_message(self, session_id: str, role: str, content: str, metadata: dict = None):
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        self.sessions[session_id].append({
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        if len(self.sessions[session_id]) > self.max_history:
            self.sessions[session_id] = self.sessions[session_id][-self.max_history:]

    def get_history(self, session_id: str) -> list[dict]:
        return self.sessions.get(session_id, [])

    def clear_session(self, session_id: str):
        self.sessions.pop(session_id, None)
