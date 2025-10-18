# Creating MCP servers in OpenMcpHub

This guide shows how to register new MCP servers using the backend API. It covers prerequisites, example payloads for different server types, and common operations.

## Prerequisites

- Backend running (Docker recommended): health at `http://localhost:8000/health` should return `{ "status": "ok" }`.
- Initial admin created and logged in to obtain a bearer token.

Quick bootstrap:

1) Check setup status: GET `/api/v1/auth/status`
2) If `setup_required` is true: POST `/api/v1/auth/setup` with `{ email, password, display_name? }`
3) Log in: POST `/api/v1/auth/login` → copy `access_token`
4) Inspect identity: GET `/api/v1/auth/me` with `Authorization: Bearer <token>`

## Create a server

POST `/api/v1/servers`

Base shape:

```
{
  "name": "unique-name",
  "server_type": "file|database|kafka|confluence|api|custom",
  "configuration": { /* type-specific settings */ },
  "endpoint_url": "https://..." ,            // for server_type=api
  "auth_type": "bearer",                     // optional
  "use_ssl": true,                            // optional, default true
  "timeout_seconds": 30,                      // optional
  "max_connections": 10,                      // optional
  "retry_attempts": 3,                        // optional
  "health_check_interval": 60,                // optional
  "allowed_group_ids": ["<aad-group-guid>"] // optional per-server ACL
}
```

Notes:
- `name` must be unique.
- For `custom` servers, health checks are skipped by default (`configuration.skip_health_check: true`), preventing false negatives for process/stdio-based MCP servers.
- The backend currently registers metadata and performs health checks; it does not launch MCP processes. You can still store `command`, `args`, and `env` in `configuration` for future runners.

### Examples

File server:
```
{
  "name": "file-local-2",
  "server_type": "file",
  "configuration": { "base_path": "/app/data/files" }
}
```

HTTP API server:
```
{
  "name": "status-api",
  "server_type": "api",
  "endpoint_url": "https://example.org",
  "configuration": { "health_path": "/health", "token_env": "MY_API_TOKEN" },
  "auth_type": "bearer"
}
```

Kafka server:
```
{
  "name": "kafka-dev",
  "server_type": "kafka",
  "configuration": { "bootstrap_servers": "kafka:29092" }
}
```

Custom (time server via uvx):
```
{
  "name": "time-nyc",
  "server_type": "custom",
  "configuration": {
    "command": "uvx",
    "args": ["mcp-server-time", "--local-timezone=America/New_York"],
    "skip_health_check": true
  }
}
```

Custom (Postgres MCP via npx):
```
{
  "name": "mcp-postgres",
  "server_type": "custom",
  "configuration": {
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-postgres", "postgresql://localhost/mydb"],
    "skip_health_check": true
  }
}
```

Custom (hevy-mcp with env):
```
{
  "name": "hevy-mcp",
  "server_type": "custom",
  "configuration": {
    "command": "npx",
    "args": ["-y", "hevy-mcp"],
    "env": { "HEVY_API_KEY": "<your key>" },
    "skip_health_check": true
  }
}
```

## PowerShell examples

Use PowerShell’s `Invoke-RestMethod` to avoid quoting issues:

```
$token = "Bearer local:you@example.com"   # replace with your token

# Create a file server
$body = @{ name = "file-local-3"; server_type = "file"; configuration = @{ base_path = "/app/data/files" } } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri http://localhost:8000/api/v1/servers -Method Post -Headers @{ Authorization = $token } -ContentType 'application/json' -Body $body

# List servers
Invoke-RestMethod -Uri http://localhost:8000/api/v1/servers -Method Get
```

## Other operations

- List: GET `/api/v1/servers`
- Status summary: GET `/api/v1/servers/status`
- Update: PUT `/api/v1/servers/{id}` with fields to change (e.g., `description`, `configuration`)
- Delete: DELETE `/api/v1/servers/{id}`
- Seed samples: POST `/api/v1/servers/seed`

## Access control per server

Add `allowed_group_ids` to restrict a server to specific Entra ID groups.

```
{
  "name": "restricted-server",
  "server_type": "file",
  "configuration": { "base_path": "/app/data/files" },
  "allowed_group_ids": ["00000000-0000-0000-0000-000000000000"]
}
```

Users outside those groups won’t see or access the server in guarded UI flows.
