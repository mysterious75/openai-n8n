from typing import Optional
from datetime import datetime, timezone
from config import get_settings
from utils.logger import get_logger
import httpx
import json

logger = get_logger(__name__)


class SheetsService:
    def __init__(self):
        settings = get_settings()
        self.credentials_path = settings.GOOGLE_SHEETS_CREDENTIALS_PATH
        self.sheet_id = settings.GOOGLE_SHEET_ID
        self._enabled = bool(self.credentials_path and self.sheet_id)
        self._access_token = None

    async def _get_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        if not self.credentials_path:
            raise ValueError("Google Sheets credentials not configured")

        async with aiofiles.open(self.credentials_path) as f:
            creds = json.loads(await f.read())

        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": creds["client_id"],
                    "client_secret": creds["client_secret"],
                    "refresh_token": creds["refresh_token"],
                    "grant_type": "refresh_token",
                },
            )
            data = response.json()
            self._access_token = data["access_token"]
            return self._access_token

    async def append_row(self, range_name: str, values: list) -> dict:
        if not self._enabled:
            logger.warning("Sheets service not configured, skipping")
            return {"status": "skipped", "reason": "not_configured"}

        token = await self._get_access_token()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        body = {"values": values, "majorDimension": "ROWS"}

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"https://sheets.googleapis.com/v4/spreadsheets/{self.sheet_id}/values/{range_name}:append",
                params={"valueInputOption": "USER_ENTERED", "insertDataOption": "INSERT_ROWS"},
                headers=headers,
                json=body,
            )
            return response.json()

    async def update_cell(self, range_name: str, value: str) -> dict:
        token = await self._get_access_token()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        body = {"values": [[value]]}

        async with httpx.AsyncClient() as client:
            response = await client.put(
                f"https://sheets.googleapis.com/v4/spreadsheets/{self.sheet_id}/values/{range_name}",
                params={"valueInputOption": "USER_ENTERED"},
                headers=headers,
                json=body,
            )
            return response.json()

    async def add_lead_row(self, lead: dict, qualification: dict = None) -> dict:
        headers = ["Name", "Email", "Company", "Role", "Source", "Message", "Score", "Intent", "Status", "Timestamp"]
        row = [
            lead.get("name", ""),
            lead.get("email", ""),
            lead.get("company", ""),
            lead.get("role", ""),
            lead.get("source", ""),
            lead.get("message", ""),
            str(qualification.get("score", "")) if qualification else "",
            qualification.get("intent", "") if qualification else "",
            qualification.get("recommended_action", "new") if qualification else "new",
            datetime.now(timezone.utc).isoformat(),
        ]

        await self.append_row("Sheet1!A:J", [row])
        logger.info("Lead added to sheet", lead_email=lead.get("email"))
        return {"status": "added", "lead": lead.get("email")}
