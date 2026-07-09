from fastapi import Header, HTTPException, Depends
from typing import Optional
from config import get_settings, Settings


async def verify_webhook_signature(
    x_api_key: str = Header(None, alias="X-API-Key"),
    settings: Settings = Depends(get_settings),
):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing API key")
    if x_api_key != settings.API_SECRET_KEY:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return True


async def verify_n8n_request(
    x_n8n_signature: Optional[str] = Header(None, alias="X-N8N-Signature"),
):
    if not x_n8n_signature:
        raise HTTPException(status_code=401, detail="Missing n8n signature")
    return True
