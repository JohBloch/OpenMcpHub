"""
MCP adapter for OpenMcpHub (stdio-based).

This small MCP server exposes a few tools by proxying to the running OpenMcpHub FastAPI backend.
Target use: Configure LM Studio (or any MCP client) to launch this script as a stdio MCP server.

Env vars:
  MCPHUB_BASE_URL   Default: http://localhost:8000
  MCPHUB_ADMIN_BEARER Optional: e.g. "local:admin@example.com" for admin-only routes

Tools exposed:
  - list_servers()               -> GET  /api/v1/servers
  - ask(question, server_name?)  -> POST /api/v1/ask
  - invoke(server_id, action, args?) -> POST /api/v1/mcp/{server_id}/invoke
  - seed_contacts(server_name, rows?) -> POST /api/v1/qa/seed-contacts

Install deps (outside core backend):
  pip install mcp==0.1.0 httpx==0.25.2 anyio

Run (Windows example):
  python backend/mcp/openmcphub_mcp_server.py
"""
import os
import anyio
import json
from typing import Any, Dict, Optional

import httpx
from mcp.server import Server
from mcp.types import (
    Tool,
    ToolInputSchema,
    TextContent,
)


BASE_URL = os.environ.get("MCPHUB_BASE_URL", "http://localhost:8000").rstrip("/")
ADMIN_BEARER = os.environ.get("MCPHUB_ADMIN_BEARER")  # optional


def _auth_headers() -> Dict[str, str]:
    if ADMIN_BEARER:
        return {"Authorization": f"Bearer {ADMIN_BEARER}"}
    return {}


server = Server("openmcphub")


@server.tool(
    "list_servers",
    "List registered MCP servers from OpenMcpHub",
    input_schema=ToolInputSchema(
        type="object",
        properties={},
        required=[],
        additionalProperties=False,
    ),
)
async def list_servers() -> TextContent:
    url = f"{BASE_URL}/api/v1/servers"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    return TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))


@server.tool(
    "ask",
    "Ask a natural language question via OpenMcpHub QA",
    input_schema=ToolInputSchema(
        type="object",
        properties={
            "question": {"type": "string"},
            "server_name": {"type": "string", "nullable": True},
            "limit": {"type": "integer", "nullable": True},
        },
        required=["question"],
        additionalProperties=False,
    ),
)
async def ask(payload: Dict[str, Any]) -> TextContent:
    url = f"{BASE_URL}/api/v1/ask"
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
    return TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))


@server.tool(
    "invoke",
    "Invoke an action on a specific server (file/api/database)",
    input_schema=ToolInputSchema(
        type="object",
        properties={
            "server_id": {"type": "integer"},
            "action": {"type": "string"},
            "args": {"type": "object"},
        },
        required=["server_id", "action"],
        additionalProperties=True,
    ),
)
async def invoke(payload: Dict[str, Any]) -> TextContent:
    server_id = payload.get("server_id")
    url = f"{BASE_URL}/api/v1/mcp/{server_id}/invoke"
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
    return TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))


@server.tool(
    "seed_contacts",
    "Seed demo contacts in a database server by name",
    input_schema=ToolInputSchema(
        type="object",
        properties={
            "server_name": {"type": "string"},
            "rows": {"type": "integer", "nullable": True},
        },
        required=["server_name"],
        additionalProperties=False,
    ),
)
async def seed_contacts(payload: Dict[str, Any]) -> TextContent:
    url = f"{BASE_URL}/api/v1/qa/seed-contacts"
    async with httpx.AsyncClient(timeout=60, headers=_auth_headers()) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
    return TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))


@server.tool(
    "proxy_list_tools",
    "List tools from a downstream MCP via OpenMcpHub proxy",
    input_schema=ToolInputSchema(
        type="object",
        properties={
            "server_id": {"type": "integer"}
        },
        required=["server_id"],
        additionalProperties=False,
    ),
)
async def proxy_list_tools(payload: Dict[str, Any]) -> TextContent:
    sid = payload.get("server_id")
    url = f"{BASE_URL}/api/v1/mcp/{sid}/tools"
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    return TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))


@server.tool(
    "proxy_call_tool",
    "Call a named tool on a downstream MCP via proxy",
    input_schema=ToolInputSchema(
        type="object",
        properties={
            "server_id": {"type": "integer"},
            "name": {"type": "string"},
            "arguments": {"type": "object", "nullable": True}
        },
        required=["server_id", "name"],
        additionalProperties=False,
    ),
)
async def proxy_call_tool(payload: Dict[str, Any]) -> TextContent:
    sid = payload.get("server_id")
    url = f"{BASE_URL}/api/v1/mcp/{sid}/tools/call"
    body = {"name": payload.get("name"), "arguments": payload.get("arguments") or {}}
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(url, json=body)
        r.raise_for_status()
        data = r.json()
    return TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))

async def amain() -> None:
    # Advertise available tools
    await server.run_stdio()


if __name__ == "__main__":
    anyio.run(amain)
