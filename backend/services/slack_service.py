from typing import Optional, Any
from datetime import datetime, timezone
from config import get_settings
from utils.logger import get_logger
import httpx

logger = get_logger(__name__)


class SlackService:
    def __init__(self):
        settings = get_settings()
        self.bot_token = settings.SLACK_BOT_TOKEN
        self.default_channel = settings.SLACK_CHANNEL
        self._enabled = bool(self.bot_token)
        self.base_url = "https://slack.com/api"

    async def send_message(
        self,
        text: str,
        channel: Optional[str] = None,
        blocks: Optional[list] = None,
        thread_ts: Optional[str] = None,
    ) -> dict:
        if not self._enabled:
            logger.warning("Slack service not configured, skipping")
            return {"status": "skipped", "reason": "not_configured"}

        headers = {
            "Authorization": f"Bearer {self.bot_token}",
            "Content-Type": "application/json",
        }

        payload = {
            "channel": channel or self.default_channel,
            "text": text,
        }

        if blocks:
            payload["blocks"] = blocks
        if thread_ts:
            payload["thread_ts"] = thread_ts

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat.postMessage",
                headers=headers,
                json=payload,
            )
            data = response.json()

            if not data.get("ok"):
                logger.error("Slack API error", error=data.get("error"))
                raise Exception(f"Slack API error: {data.get('error')}")

            logger.info("Slack message sent", channel=payload["channel"])
            return data

    async def send_lead_notification(self, lead_data: dict, qualification: dict):
        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": f"New Lead: {lead_data.get('name')}"},
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Company:* {lead_data.get('company', 'N/A')}"},
                    {"type": "mrkdwn", "text": f"*Role:* {lead_data.get('role', 'N/A')}"},
                    {"type": "mrkdwn", "text": f"*Score:* {qualification.get('score', 'N/A')}/100"},
                    {"type": "mrkdwn", "text": f"*Intent:* {qualification.get('intent', 'N/A')}"},
                ],
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Summary:*\n{qualification.get('summary', 'N/A')}"},
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Recommended Action:*\n{qualification.get('recommended_action', 'N/A')}"},
            },
            {
                "type": "actions",
                "elements": [
                    {"type": "button", "text": {"type": "plain_text", "text": "View Lead"}, "style": "primary", "action_id": "view_lead"},
                    {"type": "button", "text": {"type": "plain_text", "text": "Assign Now"}, "style": "danger", "action_id": "assign_lead"},
                ],
            },
        ]

        return await self.send_message(
            text=f"New lead: {lead_data.get('name')} from {lead_data.get('company', 'N/A')}",
            blocks=blocks,
        )

    async def send_alert(self, message: str, level: str = "info"):
        emoji = {"info": ":information_source:", "warning": ":warning:", "error": ":x:", "success": ":white_check_mark:"}
        return await self.send_message(f"{emoji.get(level, '')} {message}")
