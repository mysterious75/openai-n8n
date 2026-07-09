"""
n8n MCP Integration Test
Tests connection and workflow execution via n8n's built-in MCP server.
Run: python test_mcp.py
"""

import asyncio
import json
from services.n8n_mcp_service import N8nMCPService


async def main():
    print("=" * 60)
    print("n8n MCP Integration Test")
    print("=" * 60)

    mcp = N8nMCPService()

    # 1. List available tools
    print("\n1. Checking MCP tools...")
    try:
        tools = await mcp._mcp_request("tools/list")
        for tool in tools.get("tools", []):
            print(f"   - {tool['name']}: {tool.get('description', '')[:80]}")
        print("   OK")
    except Exception as e:
        print(f"   FAILED: {e}")

    # 2. Search workflows
    print("\n2. Searching workflows...")
    try:
        wfs = await mcp.search_workflows()
        print(f"   Found {len(wfs)} workflows:")
        for wf in wfs:
            print(f"   - {wf['id']}: {wf.get('name', 'unnamed')} (active: {wf.get('active', False)})")
    except Exception as e:
        print(f"   FAILED: {e}")

    # 3. Check if our workflows exist
    print("\n3. Checking for our automation workflows...")
    for name in ["Lead", "Customer Support", "Document", "Meeting", "AI Agent"]:
        try:
            results = await mcp.search_workflows(query=name)
            if results:
                print(f"   - {name}: Found ({len(results)} results)")
            else:
                print(f"   - {name}: Not found (import via n8n UI)")
        except Exception as e:
            print(f"   - {name}: ERROR - {e}")

    print("\n" + "=" * 60)
    print("Done. MCP connection:", "WORKING" if tools else "FAILED")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
