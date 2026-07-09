"""
n8n MCP Client Service
Uses n8n's built-in MCP server (Model Context Protocol) to execute workflows.
"""

import httpx
import json
from typing import Optional, Any
from datetime import datetime, timezone
from config import get_settings
from utils.logger import get_logger

logger = get_logger(__name__)


class N8nMCPService:
    def __init__(self):
        settings = get_settings()
        self.mcp_url = "http://localhost:5678/mcp-server/http"
        self.api_key = settings.N8N_API_KEY
        self._request_id = 0

    async def _mcp_request(self, method: str, params: dict = None) -> dict:
        self._request_id += 1
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        body = {
            "jsonrpc": "2.0",
            "id": self._request_id,
            "method": method,
            "params": params or {},
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.mcp_url, headers=headers, json=body, timeout=30
            )
            data = response.text

            events = []
            for line in data.split("\n"):
                if line.startswith("data: "):
                    events.append(json.loads(line[6:]))

            if events:
                return events[0].get("result", events[0])
            return {"error": "no response"}

    async def search_workflows(self, query: str = None, limit: int = 20) -> list[dict]:
        params = {"limit": limit}
        if query:
            params["query"] = query
        result = await self._mcp_request("tools/call", {
            "name": "search_workflows",
            "arguments": params,
        })
        return result.get("data", [])

    async def execute_workflow(self, workflow_id: str, data: dict = None) -> dict:
        params = {"workflowId": workflow_id}
        if data:
            params["data"] = data
        result = await self._mcp_request("tools/call", {
            "name": "execute_workflow",
            "arguments": params,
        })
        return result

    async def get_execution(self, execution_id: str) -> dict:
        result = await self._mcp_request("tools/call", {
            "name": "get_execution",
            "arguments": {"executionId": execution_id},
        })
        return result

    async def trigger_lead_workflow(self, lead_data: dict) -> dict:
        wfs = await self.search_workflows(query="Lead Automation")
        if not wfs:
            return {"error": "Lead workflow not found in n8n"}
        return await self.execute_workflow(wfs[0]["id"], lead_data)

    async def trigger_support_workflow(self, query_data: dict) -> dict:
        wfs = await self.search_workflows(query="Customer Support")
        if not wfs:
            return {"error": "Support workflow not found"}
        return await self.execute_workflow(wfs[0]["id"], query_data)

    async def trigger_document_workflow(self, doc_data: dict) -> dict:
        wfs = await self.search_workflows(query="Document Automation")
        if not wfs:
            return {"error": "Document workflow not found"}
        return await self.execute_workflow(wfs[0]["id"], doc_data)

    async def trigger_meeting_workflow(self, meeting_data: dict) -> dict:
        wfs = await self.search_workflows(query="Meeting Automation")
        if not wfs:
            return {"error": "Meeting workflow not found"}
        return await self.execute_workflow(wfs[0]["id"], meeting_data)
