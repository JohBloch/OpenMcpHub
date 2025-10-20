# OpenMcpHub Gateway — Usage and Authentication

This document explains how to connect MCP clients (for example LM Studio) to MCP servers via the OpenMcpHub WebSocket gateway.

## Gateway endpoints

- Transparent per-server proxy (recommended for clients that support WebSockets):

  ws://<hub-host>:8000/api/v1/mcp/gateway?server_id=<ID>

  Example: `ws://localhost:8000/api/v1/mcp/gateway?server_id=42`

- Control-mode (single-shot list/connect):

  Connect to ws://<hub>/api/v1/mcp/gateway then send a JSON control message such as:

  ```json
  { "action": "list" }
  ```

  or

  ```json
  { "action": "connect", "server_id": 42 }
  ```

## Authentication

The gateway supports two authentication methods. For production, prefer a Bearer token (Authorization header) over API keys in query strings.

### Bearer token (recommended)

1. Create or ensure an admin user exists via `POST /api/v1/auth/setup` or use an existing `local:` token.
2. Get a token with:

   POST /api/v1/auth/login
   Body: { "email": "admin@example.com", "password": "..." }

   The response contains `token` which will look like `local:admin@example.com`.

3. Use the token in the Authorization header when creating the WebSocket connection.

   Example header:

   Authorization: Bearer local:admin@example.com

   If using a WebSocket client library, attach the header during the handshake.

### API key (convenience) — header-only (recommended)

If you prefer API keys over user tokens, provide them via a request header rather than a query string. Use the `X-Api-Key` header:

- Configure API keys by setting the `HUB_API_KEYS` environment variable (comma-separated list) or by adding keys to `auth.json` under the `api_keys` array.
- Example connection using a header:

  Header: X-Api-Key: MY_KEY

  ws://localhost:8000/api/v1/mcp/gateway?server_id=42

Migration note: older clients that used `?api_key=` should be migrated to set the `X-Api-Key` header. Query-string API keys are no longer recommended and may be rejected by default in newer releases.

Note: the built-in QA HTTP endpoint POST /api/v1/ask has been removed — OpenMcpHub now acts as a pass-through MCP hub/gateway only. Clients should communicate with registered MCP servers via the WebSocket gateway at `/api/v1/mcp/gateway` or use the per-server endpoints exposed by those servers. If your tooling previously relied on `/api/v1/ask`, update it to call the downstream MCP server directly or use an external QA service.

## LM Studio

When generating LM Studio config with `/api/v1/clients/lmstudio/mcp-config`, the response now includes a hub entry so LM Studio can optionally connect to the hub itself. If you want LM Studio to connect to a specific server through the hub, use the per-server `?server_id=` URL pattern.

## Example: quick test with websocat

List servers:

```bash
# Using websocat to list (control-mode)
websocat ws://localhost:8000/api/v1/mcp/gateway -H "Authorization: Bearer local:admin@example.com" -n <<< '{"action":"list"}'
```

Connect to server 42 (transparent proxy):

```bash
# websocat will proxy stdin/stdout to the MCP server via the hub
websocat --header="Authorization: Bearer local:admin@example.com" ws://localhost:8000/api/v1/mcp/gateway?server_id=42
```

## Security recommendations

- Use TLS (wss) in production. Configure your reverse proxy / TLS terminator to provide secure WebSocket endpoints.
- Prefer Bearer auth headers over query-string API keys.
- Rotate API keys regularly and keep them out of logs.

---

If you'd like, I can add a small UI helper in the Overview page that shows the Authorization header pre-filled for your logged-in user, or implement a one-time auth handshake over the WebSocket for improved privacy.