from typing import Optional
from config import get_settings
from utils.logger import get_logger
import httpx

logger = get_logger(__name__)


class CRMService:
    def __init__(self):
        settings = get_settings()
        self.api_url = settings.CRM_API_URL
        self.api_key = settings.CRM_API_KEY
        self._enabled = bool(self.api_url and self.api_key)

    async def create_contact(self, lead_data: dict, qualification: dict = None) -> dict:
        if not self._enabled:
            logger.warning("CRM not configured, skipping")
            return {"status": "skipped", "reason": "not_configured"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "name": lead_data.get("name"),
            "email": lead_data.get("email"),
            "phone": lead_data.get("phone"),
            "company": lead_data.get("company"),
            "source": lead_data.get("source"),
            "notes": lead_data.get("message"),
        }

        if qualification:
            payload["lead_score"] = qualification.get("score")
            payload["intent"] = qualification.get("intent")
            payload["ai_summary"] = qualification.get("summary")

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_url}/contacts",
                headers=headers,
                json=payload,
            )
            data = response.json()
            logger.info("CRM contact created", contact_id=data.get("id"))
            return data

    async def update_deal_stage(self, deal_id: str, stage: str) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient() as client:
            response = await client.patch(
                f"{self.api_url}/deals/{deal_id}",
                headers=headers,
                json={"stage": stage},
            )
            return response.json()

    async def log_activity(self, contact_id: str, activity_type: str, description: str) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "contact_id": contact_id,
            "type": activity_type,
            "description": description,
            "timestamp": "2024-01-01T00:00:00Z",
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_url}/activities",
                headers=headers,
                json=payload,
            )
            return response.json()
