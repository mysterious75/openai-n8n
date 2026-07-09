from typing import Optional
from datetime import datetime, timezone
from config import get_settings
from utils.logger import get_logger
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import aiofiles
import os

logger = get_logger(__name__)


class EmailService:
    def __init__(self):
        settings = get_settings()
        self.host = settings.SMTP_HOST
        self.port = settings.SMTP_PORT
        self.user = settings.SMTP_USER
        self.password = settings.SMTP_PASSWORD
        self._enabled = all([self.host, self.user, self.password])

    async def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        cc: Optional[list] = None,
        bcc: Optional[list] = None,
        attachments: Optional[list] = None,
    ) -> dict:
        if not self._enabled:
            logger.warning("Email service not configured, skipping send")
            return {"status": "skipped", "reason": "not_configured"}

        msg = MIMEMultipart("alternative")
        msg["From"] = self.user
        msg["To"] = to
        msg["Subject"] = subject

        if cc:
            msg["Cc"] = ", ".join(cc)
        if bcc:
            msg["Bcc"] = ", ".join(bcc)

        msg.attach(MIMEText(body, "plain"))
        if html_body:
            msg.attach(MIMEText(html_body, "html"))

        if attachments:
            for filepath in attachments:
                if os.path.exists(filepath):
                    async with aiofiles.open(filepath, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(await f.read())
                        encoders.encode_base64(part)
                        part.add_header(
                            "Content-Disposition",
                            f"attachment; filename={os.path.basename(filepath)}",
                        )
                        msg.attach(part)

        all_recipients = [to]
        if cc:
            all_recipients.extend(cc)
        if bcc:
            all_recipients.extend(bcc)

        try:
            with smtplib.SMTP(self.host, self.port) as server:
                server.starttls()
                server.login(self.user, self.password)
                server.sendmail(self.user, all_recipients, msg.as_string())

            logger.info("Email sent", to=to, subject=subject)
            return {
                "status": "sent",
                "to": to,
                "subject": subject,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            logger.error("Failed to send email", to=to, error=str(e))
            raise

    async def send_template(
        self,
        to: str,
        template_name: str,
        template_data: dict,
        subject: str,
    ) -> dict:
        body = self._render_template(template_name, template_data)
        return await self.send_email(to=to, subject=subject, body=body)

    def _render_template(self, template_name: str, data: dict) -> str:
        templates = {
            "lead_reply": """Hi {lead_name},

Thank you for reaching out!

{personalized_message}

Best regards,
AI Automation Team""",
            "support_reply": """Hi {customer_name},

Regarding your query: {issue_summary}

{resolution}

Best regards,
Support Team""",
            "meeting_summary": """Hi {participant_name},

Here's your meeting summary:

{summary}

Action Items:
{action_items}

Best regards,
AI Automation Team""",
        }

        template = templates.get(template_name, "")
        return template.format(**data)
