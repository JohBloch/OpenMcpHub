# OpenMcpHub MCP Adapter

This small MCP server wraps your running OpenMcpHub FastAPI backend and exposes a few tools over stdio so MCP clients like LM Studio can use them.

Tools exposed
- list_servers() → GET /api/v1/servers
NOTE: The legacy QA endpoint `POST /api/v1/ask` has been removed from OpenMcpHub. OpenMcpHub is now a pass-through MCP hub. To perform QA-style queries, send requests directly to the target MCP server or wire an external QA microservice that uses the MCP protocol.
- invoke(server_id, action, args?) → POST /api/v1/mcp/{server_id}/invoke
- seed_contacts(server_name, rows?) → POST /api/v1/qa/seed-contacts

Prerequisites
- Python 3.10+
- A running OpenMcpHub backend (http://localhost:8000 by default)

Install dependencies (outside core backend)
```
pip install mcp==0.1.0 httpx==0.25.2 anyio
```

Environment variables
- MCPHUB_BASE_URL: default http://localhost:8000
- MCPHUB_ADMIN_BEARER: optional admin bearer (e.g., local:admin@example.com) for admin-only routes

Run locally (Windows)
```
python backend/mcp/openmcphub_mcp_server.py
```

Configure LM Studio (MCP JSON)
Add an entry that launches this server via stdio. Example:
```json
{
  "mcpServers": [
    {
      "name": "openmcphub",
      "command": "python",
      "args": [
        "c:/projects/OpenMcpHub/backend/mcp/openmcphub_mcp_server.py"
      ],
      "env": {
        "MCPHUB_BASE_URL": "http://localhost:8000",
        "MCPHUB_ADMIN_BEARER": "local:admin@example.com"
      }
    }
  ]
}
```

Notes
- This adapter only proxies existing hub features; it does not bypass your backend's read-only DB guard.
- If you need more tools exposed, mirror new endpoints here.
