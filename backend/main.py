"""
Simple FastAPI app for testing MCPHub backend
"""
import asyncio
import json
import hashlib
import hmac
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException, Response, Body, WebSocket
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest
from sqlalchemy import text

from db_core import db_manager, init_database
from models.sqlmodel_models import (
    McpServer,
    McpServerStatus,
    McpServerType,
    McpServerCreate,
    McpServerUpdate,
)
from services.mcp_service import McpServerService
import httpx
import websockets
from urllib.parse import urljoin
from services.mcp_proxy_service import McpProxyService


SCHEDULER_TASK: Optional[asyncio.Task] = None
HEALTH_SCAN_INTERVAL_SECONDS = 60

@asynccontextmanager
async def lifespan(app: FastAPI):
    global SCHEDULER_TASK
    # Initialize database schema on startup (works for SQLite tests too)
    try:
        init_database()
        print("[lifespan] Database schema initialized")
    except Exception as e:
        print(f"[lifespan] Database init failed: {e}")
    # Start health scan scheduler
    if SCHEDULER_TASK is None:
        SCHEDULER_TASK = asyncio.create_task(_periodic_health_scan())
    try:
        yield
    finally:
        if SCHEDULER_TASK:
            SCHEDULER_TASK.cancel()


app = FastAPI(title="MCPHub Test API", version="1.0.0", lifespan=lifespan)

# Metrics
REQUEST_COUNTER = (
    Counter("mcphub_requests_total", "Total requests received", ["endpoint"]) 
    if os.getenv("ENABLE_METRICS", "true").lower() == "true" 
    else None
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8080",
        "http://localhost:8080",
        "http://localhost:4200",
        "http://localhost:4201",
        "http://localhost:4202",
        "http://localhost:4203",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    if REQUEST_COUNTER:
        REQUEST_COUNTER.labels(endpoint="health").inc()
    return {
        "status": "ok",
    "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": os.environ.get("ENVIRONMENT", "development"),
    }


@app.get("/api/v1/health")
async def health_check_v1():
    if REQUEST_COUNTER:
        REQUEST_COUNTER.labels(endpoint="health_v1").inc()
    return {
        "status": "ok",
    "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": os.environ.get("ENVIRONMENT", "development"),
    }


@app.get("/metrics", include_in_schema=False)
async def metrics():
    if os.getenv("ENABLE_METRICS", "true").lower() != "true":
        raise HTTPException(status_code=404, detail="Metrics disabled")
    data = generate_latest()
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)


@app.get("/api/v1/mcp/{server_id}/tools")
async def mcp_proxy_list_tools(server_id: int):
    """List tools from a downstream MCP server via proxy.
    Requires the server configuration to include 'websocket_url'.
    """
    with db_manager.get_session() as session:
        svc = McpServerService(session)
        server = svc.get_server(server_id)
        if not server:
            raise HTTPException(status_code=404, detail="Server not found")
        cfg = server.configuration or {}
        ws_url = cfg.get("websocket_url")
        if not ws_url:
            raise HTTPException(status_code=400, detail="Server missing 'websocket_url' in configuration")
        proxy = McpProxyService()
        try:
            result = await proxy.list_tools(ws_url)
            return {"ok": True, "tools": result}
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"MCP proxy error: {e}")


@app.post("/api/v1/mcp/{server_id}/tools/call")
async def mcp_proxy_call_tool(server_id: int, payload: Dict[str, Any] = Body(...)):
    """Call a tool on a downstream MCP server via proxy.
    Body: { "name": "toolName", "arguments": { ... } }
    """
    name = (payload or {}).get("name")
    arguments = (payload or {}).get("arguments") or {}
    if not name:
        raise HTTPException(status_code=400, detail="Missing 'name'")
    with db_manager.get_session() as session:
        svc = McpServerService(session)
        server = svc.get_server(server_id)
        if not server:
            raise HTTPException(status_code=404, detail="Server not found")
        cfg = server.configuration or {}
        ws_url = cfg.get("websocket_url")
        if not ws_url:
            raise HTTPException(status_code=400, detail="Server missing 'websocket_url' in configuration")
        proxy = McpProxyService()
        try:
            result = await proxy.call_tool(ws_url, name, arguments)
            return {"ok": True, "result": result}
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"MCP proxy error: {e}")


@app.websocket("/api/v1/mcp/gateway")
async def mcp_gateway(ws: WebSocket):
    """Simple MCP gateway WebSocket endpoint.

    Protocol (JSON messages):
      {"action": "list"} -> returns {"ok": true, "servers": [{id,name,server_type,status}]}
      {"action": "connect", "server_id": <int>} -> gateway will open a websocket to the target server's websocket_url
         and then proxy binary/text messages between client and target until either side closes.
    Only servers with configuration.websocket_url are supported for proxy connect.
    """
    # Accept connection
    await ws.accept()
    # Authentication: allow either Authorization Bearer token (local:...) or api_key query param
    # api keys may be defined in env HUB_API_KEYS as comma-separated, or in the auth store under 'api_keys'
    def _valid_api_key(key: str) -> bool:
        if not key:
            return False
        env_keys = os.getenv("HUB_API_KEYS")
        if env_keys:
            for ek in [k.strip() for k in env_keys.split(",") if k.strip()]:
                if ek == key:
                    return True
        # Check local auth store
        store = _read_auth_store()
        api_keys = store.get("api_keys") or []
        if key in api_keys:
            return True
        return False

    # Check Authorization header (if present)
    auth_header = None
    try:
        auth_header = ws.headers.get("authorization")
    except Exception:
        auth_header = None
    ok_auth = False
    if auth_header and auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1]
        # allow local: tokens created by auth_login or ADMIN_BEARER env
        if token.startswith("local:"):
            ok_auth = True
        elif os.getenv("MCPHUB_ADMIN_BEARER") and token == os.getenv("MCPHUB_ADMIN_BEARER"):
            ok_auth = True

    # Check API key header (preferred) or Authorization: ApiKey <key>
    if not ok_auth:
        try:
            api_key_hdr = ws.headers.get('x-api-key') or ws.headers.get('X-Api-Key')
        except Exception:
            api_key_hdr = None
        if api_key_hdr and _valid_api_key(api_key_hdr):
            ok_auth = True
        else:
            # Also allow Authorization: ApiKey <key>
            if auth_header and auth_header.lower().startswith('apikey '):
                k = auth_header.split(' ', 1)[1]
                if _valid_api_key(k):
                    ok_auth = True

    if not ok_auth:
        # Inform client and close
        try:
            await ws.send_text(json.dumps({"ok": False, "error": "authorization required"}))
        except Exception:
            pass
        try:
            await ws.close(code=4401)
        except Exception:
            pass
        return
    try:
        # If a server_id query param is provided, treat this as a transparent proxy for that server.
        qs = ws.query_params
        sid_param = qs.get("server_id")
        if sid_param:
            try:
                sid = int(sid_param)
            except Exception:
                await ws.send_text(json.dumps({"ok": False, "error": "invalid server_id"}))
                await ws.close()
                return
            with db_manager.get_session() as session:
                svc = McpServerService(session)
                server = svc.get_server(sid)
                if not server:
                    await ws.send_text(json.dumps({"ok": False, "error": "server not found"}))
                    await ws.close()
                    return
                cfg = server.configuration or {}
                target_ws = cfg.get("websocket_url")
                if not target_ws:
                    await ws.send_text(json.dumps({"ok": False, "error": "server has no websocket_url"}))
                    await ws.close()
                    return

            # Establish websocket to target and proxy raw frames both directions
            try:
                async with websockets.connect(target_ws, ping_interval=None) as target:
                    # Now forward frames transparently until disconnect
                    async def client_to_target():
                        try:
                            while True:
                                ev = await ws.receive()
                                if ev.get("type") == "websocket.receive":
                                    if "text" in ev:
                                        await target.send(ev["text"])
                                    elif "bytes" in ev:
                                        await target.send(ev["bytes"])
                                elif ev.get("type") == "websocket.disconnect":
                                    break
                        except Exception:
                            pass

                    async def target_to_client():
                        try:
                            while True:
                                msg = await target.recv()
                                if isinstance(msg, bytes):
                                    await ws.send_bytes(msg)
                                else:
                                    await ws.send_text(msg)
                        except Exception:
                            pass

                    tasks = [asyncio.create_task(client_to_target()), asyncio.create_task(target_to_client())]
                    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                    for t in pending:
                        t.cancel()
            except Exception as e:
                await ws.send_text(json.dumps({"ok": False, "error": f"proxy connect failed: {e}"}))
                await ws.close()
                return

            # clean close
            try:
                await ws.close()
            except Exception:
                pass
            return

        # Otherwise accept a JSON control message for single-shot operations (list/connect)
        try:
            msg_raw = await ws.receive_text()
            msg = json.loads(msg_raw)
        except Exception:
            await ws.send_text(json.dumps({"ok": False, "error": "invalid json or no control message"}))
            await ws.close()
            return

        action = msg.get("action")
        if action == "list":
            with db_manager.get_session() as session:
                svc = McpServerService(session)
                servers = svc.get_servers()
                out = [
                    {"id": s.id, "name": s.name, "server_type": s.server_type, "status": s.status}
                    for s in servers
                ]
            await ws.send_text(json.dumps({"ok": True, "servers": out}))
            await ws.close()
            return

        if action == "connect":
            sid = msg.get("server_id")
            if not isinstance(sid, int):
                await ws.send_text(json.dumps({"ok": False, "error": "missing server_id"}))
                await ws.close()
                return
            with db_manager.get_session() as session:
                svc = McpServerService(session)
                server = svc.get_server(sid)
                if not server:
                    await ws.send_text(json.dumps({"ok": False, "error": "server not found"}))
                    await ws.close()
                    return
                cfg = server.configuration or {}
                target_ws = cfg.get("websocket_url")
                if not target_ws:
                    await ws.send_text(json.dumps({"ok": False, "error": "server has no websocket_url"}))
                    await ws.close()
                    return

            # Similar transparent proxy as above
            try:
                async with websockets.connect(target_ws, ping_interval=None) as target:
                    await ws.send_text(json.dumps({"ok": True, "proxy": "connected"}))

                    async def client_to_target():
                        try:
                            while True:
                                ev = await ws.receive()
                                if ev.get("type") == "websocket.receive":
                                    if "text" in ev:
                                        await target.send(ev["text"])
                                    elif "bytes" in ev:
                                        await target.send(ev["bytes"])
                                elif ev.get("type") == "websocket.disconnect":
                                    break
                        except Exception:
                            pass

                    async def target_to_client():
                        try:
                            while True:
                                msg = await target.recv()
                                if isinstance(msg, bytes):
                                    await ws.send_bytes(msg)
                                else:
                                    await ws.send_text(msg)
                        except Exception:
                            pass

                    tasks = [asyncio.create_task(client_to_target()), asyncio.create_task(target_to_client())]
                    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                    for t in pending:
                        t.cancel()
            except Exception as e:
                await ws.send_text(json.dumps({"ok": False, "error": f"proxy connect failed: {e}"}))
                await ws.close()
                return

            try:
                await ws.close()
            except Exception:
                pass
            return

        await ws.send_text(json.dumps({"ok": False, "error": "unknown action"}))
        await ws.close()
        return
    except Exception:
        try:
            await ws.close()
        except Exception:
            pass


@app.post("/api/v1/ask")
async def ask_question(payload: Dict[str, Any]):
    """Thin route that delegates to QaService for natural-language → DB lookups."""
    from services.qa_service import QaService
    svc = QaService()
    result = svc.answer(payload or {})
    if not result:
        raise HTTPException(status_code=500, detail="Empty QA result")
    return result


@app.post("/api/v1/qa/seed-contacts")
async def seed_contacts(payload: Dict[str, Any]):
    """
    Creates a simple contacts table and inserts fake rows into the specified database server by name.
    Input JSON: { "server_name": "postgres-local", "rows": 200 }
    Supported columns: first_name, last_name, full_name, email, phone
    """
    from services.mcp_service import McpServerService
    from db_core import db_manager
    from sqlalchemy import create_engine, text as sql_text
    import random

    server_name = (payload or {}).get("server_name")
    rows = int((payload or {}).get("rows") or 200)
    if not server_name:
        raise HTTPException(status_code=400, detail="Missing server_name")

    with db_manager.get_session() as session:
        svc = McpServerService(session)
        server = svc.get_server_by_name(server_name)
        if not server:
            raise HTTPException(status_code=404, detail="Server not found")
        cfg = server.configuration or {}
        conn_str = (
            cfg.get("connection_string")
            or cfg.get("postgres_connection_string")
            or cfg.get("POSTGRES_CONNECTION_STRING")
        )
        if not conn_str:
            raise HTTPException(status_code=400, detail="Server missing connection string")

        engine = create_engine(conn_str, pool_pre_ping=True, future=True)
        first_names = ["Ole", "Anna", "Peter", "Mette", "Lars", "Sofie", "Jens", "Karin", "Thomas", "Line",
                       "Niels", "Camilla", "Henrik", "Maria", "Anders", "Pernille", "Christian", "Louise", "Mads", "Ida"]
        last_names = ["Jensen", "Nielsen", "Hansen", "Pedersen", "Andersen", "Christensen", "Larsen", "Madsen", "Olsen", "Thomsen"]

        with engine.begin() as con:
            con.execute(sql_text(
                """
                CREATE TABLE IF NOT EXISTS contacts (
                  id SERIAL PRIMARY KEY,
                  first_name VARCHAR(100),
                  last_name VARCHAR(100),
                  full_name VARCHAR(200),
                  email VARCHAR(200),
                  phone VARCHAR(50)
                )
                """
            ))
            # Ensure required columns exist even if a conflicting table schema already existed
            # (Postgres supports IF NOT EXISTS on ADD COLUMN)
            con.execute(sql_text("ALTER TABLE contacts ADD COLUMN IF NOT EXISTS first_name VARCHAR(100)"))
            con.execute(sql_text("ALTER TABLE contacts ADD COLUMN IF NOT EXISTS last_name VARCHAR(100)"))
            con.execute(sql_text("ALTER TABLE contacts ADD COLUMN IF NOT EXISTS full_name VARCHAR(200)"))
            con.execute(sql_text("ALTER TABLE contacts ADD COLUMN IF NOT EXISTS email VARCHAR(200)"))
            con.execute(sql_text("ALTER TABLE contacts ADD COLUMN IF NOT EXISTS phone VARCHAR(50)"))
            # Simple clear to avoid duplicates during repeated seeding
            con.execute(sql_text("DELETE FROM contacts"))

            def gen_phone() -> str:
                # Danish-like format: +45 12 34 56 78
                digits = ''.join(str(random.randint(0,9)) for _ in range(8))
                return "+45 " + ' '.join([digits[i:i+2] for i in range(0,8,2)])

            batch = []
            for i in range(rows):
                fn = random.choice(first_names)
                ln = random.choice(last_names)
                full = f"{fn} {ln}"
                email = f"{fn.lower()}.{ln.lower()}_{i}@example.com"
                phone = gen_phone()
                batch.append({"first_name": fn, "last_name": ln, "full_name": full, "email": email, "phone": phone})

            # Insert in batches for performance
            insert_sql = sql_text("""
                INSERT INTO contacts (first_name, last_name, full_name, email, phone)
                VALUES (:first_name, :last_name, :full_name, :email, :phone)
            """)
            for rec in batch:
                con.execute(insert_sql, rec)

        try:
            engine.dispose()
        except Exception:
            pass

    return {"seeded": rows, "server": server_name, "table": "contacts"}


def _require_admin(Authorization: Optional[str] = Header(default=None)) -> str:
    """Minimal admin check using the local auth store and Bearer token.
    Returns the admin email if authorized, raises HTTP 401/403 otherwise.
    """
    if not Authorization or not Authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    token = Authorization.split(" ", 1)[1]
    if not token.startswith("local:"):
        raise HTTPException(status_code=401, detail="Unsupported token")
    email = token.split(":", 1)[1]
    store = _read_auth_store()
    admin = store.get("admin") or {}
    if email != admin.get("email"):
        raise HTTPException(status_code=403, detail="Admin required")
    return email


@app.post("/api/v1/schema/catalog/refresh")
async def refresh_schema_catalog(payload: Dict[str, Any] = Body(default_factory=dict), Authorization: Optional[str] = Header(default=None)):
    _require_admin(Authorization)
    """Refresh the schema catalog for one database server or all.
    Body: {"server_name": "optional"}
    """
    from services.schema_catalog_service import SchemaCatalogService
    server_name = (payload or {}).get("server_name")
    with db_manager.get_session() as session:
        svc = SchemaCatalogService(session)
        summary = svc.refresh(server_name=server_name)
        return summary


@app.get("/api/v1/schema/catalog")
async def get_schema_catalog(server_name: Optional[str] = None, Authorization: Optional[str] = Header(default=None)):
    _require_admin(Authorization)
    from services.schema_catalog_service import SchemaCatalogService
    with db_manager.get_session() as session:
        svc = SchemaCatalogService(session)
        data = svc.list_catalog(server_name=server_name)
        return data


@app.get("/api/v1/servers")
async def get_servers():
    with db_manager.get_session() as session:
        svc = McpServerService(session)
        servers = svc.get_servers()
        return [
            {
                "id": s.id,
                "name": s.name,
                "status": s.status,
                # Keep both keys for backward compatibility; frontend reads server_type
                "server_type": s.server_type,
                "type": s.server_type,
                "last_health_ok": s.last_health_ok,
                "last_health_check_at": s.last_health_check_at,
            }
            for s in servers
        ]


@app.get("/api/v1/clients/lmstudio/mcp-config")
async def get_lmstudio_mcp_config():
    """Generate a minimal LM Studio MCP configuration from registered servers.
    This is a pass-through: LM Studio will connect directly to each server, not through the hub.

    Mapping conventions per server.configuration:
    - For stdio MCP servers: set 'mcp_command', optional 'mcp_args' (list of strings), optional 'mcp_env' (dict)
    - For WebSocket MCP servers: set 'websocket_url'
    - Optional: 'working_directory' to set the process cwd for stdio servers
    """
    def as_stdio_entry(name: str, cfg: dict) -> dict:
        cmd = cfg.get("mcp_command")
        if not cmd:
            return {}
        entry = {
            "name": name,
            "command": cmd,
        }
        args = cfg.get("mcp_args")
        if isinstance(args, list):
            entry["args"] = args
        env = cfg.get("mcp_env")
        if isinstance(env, dict):
            entry["env"] = env
        cwd = cfg.get("working_directory")
        if isinstance(cwd, str) and cwd:
            entry["cwd"] = cwd
        return entry

    def as_ws_entry(name: str, cfg: dict) -> dict:
        url = cfg.get("websocket_url")
        if not url:
            return {}
        return {
            "name": name,
            "transport": "websocket",
            "url": url,
        }

    # Build a hub entry so LM Studio can connect to the OpenMcpHub gateway
    base_url = os.environ.get("MCPHUB_BASE_URL", "http://localhost:8000").rstrip("/")
    ws_base = base_url.replace("https://", "wss://").replace("http://", "ws://")
    hub_entry = {
        "name": "OpenMcpHub (gateway)",
        "transport": "websocket",
        "url": f"{ws_base}/api/v1/mcp/gateway",
    }

    with db_manager.get_session() as session:
        svc = McpServerService(session)
        servers = svc.get_servers()
        entries = []
        for s in servers:
            cfg = s.configuration or {}
            entry = {}
            if cfg.get("mcp_command"):
                entry = as_stdio_entry(s.name, cfg)
            elif cfg.get("websocket_url"):
                entry = as_ws_entry(s.name, cfg)
            if entry:
                entries.append(entry)
        # LM Studio expects an object with mcpServers array
    # Prepend the hub gateway entry so clients can optionally connect via the hub
    return {"mcpServers": [hub_entry] + entries}


@app.get("/api/v1/servers/search")
async def search_servers(q: Optional[str] = None):
    """Fritekst-søgning udført i databasen (name/description, case-insensitive)."""
    if not q or not str(q).strip():
        return []
    q_lower = str(q).strip().lower()
    with db_manager.get_session() as session:
        try:
            from sqlmodel import select
            from sqlalchemy import or_, func
            stmt = select(McpServer).where(
                or_(
                    func.lower(McpServer.name).like(f"%{q_lower}%"),
                    func.lower(func.coalesce(McpServer.description, "")).like(f"%{q_lower}%")
                )
            )
            result = session.execute(stmt)
            servers = [row[0] for row in result.fetchall()]
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Search error: {e}")
        return [
            {
                "id": s.id,
                "name": s.name,
                "status": s.status,
                "server_type": s.server_type,
                "type": s.server_type,
                "last_health_ok": s.last_health_ok,
                "last_health_check_at": s.last_health_check_at,
            }
            for s in servers
        ]


@app.post("/api/v1/servers")
async def create_server(payload: Dict[str, Any]):
    """Create a new MCP server (minimal variant)."""
    with db_manager.get_session() as session:
        svc = McpServerService(session)
        data = dict(payload or {})
        # Normalize and apply sensible defaults expected by service validation
        server_type_val = str(data.get("server_type", "")).lower() if data.get("server_type") is not None else ""
        if server_type_val:
            data["server_type"] = server_type_val
        if server_type_val == "file":
            cfg = dict(data.get("configuration") or {})
            cfg.setdefault("base_path", "/app/data/files")
            data["configuration"] = cfg
        server = await svc.register_server(data)
        return {"id": server.id, "name": server.name}


@app.put("/api/v1/servers/{server_id}")
async def update_server(server_id: int, payload: Dict[str, Any]):
    with db_manager.get_session() as session:
        svc = McpServerService(session)
        updates = {k: v for k, v in (payload or {}).items() if v is not None}
        updated = await svc.update_server(server_id, updates)
        if not updated:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"id": updated.id, "name": updated.name}


@app.delete("/api/v1/servers/{server_id}")
async def delete_server(server_id: int):
    with db_manager.get_session() as session:
        svc = McpServerService(session)
        ok = await svc.delete_server(server_id)
        if not ok:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"deleted": True, "id": server_id}


@app.post("/api/v1/servers/seed")
async def seed_servers():
    created: List[str] = []
    with db_manager.get_session() as session:
        # Ensure tables exist (useful for tests with SQLite / TestClient usage)
        try:
            init_database()
        except Exception:
            pass
        existing = session.get(McpServer, 1)
        if existing:
            return {"message": "Servers already exist", "created": 0}
        samples = [
            dict(
                name="file-local",
                server_type=McpServerType.FILE,
                configuration={"base_path": "/app/data/files"},
                status=McpServerStatus.INACTIVE,
            ),
            dict(
                name="kafka-cluster",
                server_type=McpServerType.KAFKA,
                configuration={"bootstrap_servers": "kafka:29092"},
                status=McpServerStatus.INACTIVE,
            ),
            dict(
                name="api-example",
                server_type=McpServerType.API,
                endpoint_url="https://example.org/health",
                configuration={},
                status=McpServerStatus.INACTIVE,
            ),
        ]
        for data in samples:
            s = McpServer(**data)
            session.add(s)
            session.commit()
            session.refresh(s)
            created.append(s.name)
    return {"message": "Seed complete", "created": len(created), "servers": created}


@app.get("/api/v1/servers/status")
async def get_all_server_status():
    with db_manager.get_session() as session:
        svc = McpServerService(session)
        servers = svc.get_servers()
        total = len(servers)
        active = sum(1 for s in servers if s.status == McpServerStatus.ACTIVE)
        error = sum(1 for s in servers if s.status == McpServerStatus.ERROR)
        configuring = sum(1 for s in servers if s.status == McpServerStatus.CONFIGURING)
        overview: List[Dict[str, Any]] = []
        for s in servers:
            overview.append(
                {
                    "id": s.id,
                    "name": s.name,
                    "status": s.status,
                    "server_type": s.server_type,
                    "last_health_ok": s.last_health_ok,
                    "last_health_check_at": s.last_health_check_at,
                }
            )
        return {
            "summary": {
                "total": total,
                "active": active,
                "error": error,
                "configuring": configuring,
            },
            "servers": overview,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


@app.get("/api/v1/db/status")
async def db_status():
    try:
        engine = db_manager.engine
        with engine.connect() as conn:
            dblist = conn.execute(text("SELECT DATABASE()"))
            dblist = dblist.fetchone()[0] if dblist else None
            tables_result = conn.execute(text("SHOW TABLES"))
            tables = [r[0] for r in tables_result.fetchall()] if tables_result else []
        return {"database": dblist, "tables": tables, "count": len(tables)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB status error: {e}")


@app.post("/api/v1/db/init")
async def db_init():
    try:
        init_database()
        return {"message": "Database init executed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Init failed: {e}")


def _default_official_registry() -> Dict[str, Any]:
    # Minimal built-in registry so the UI has data without external config
    categories = {
        "messaging": {
            "display_name": "Messaging & Streaming",
            "description": "Kafka, RabbitMQ, and other message brokers",
            "icon": "message-square",
        },
        "database": {
            "display_name": "Databases",
            "description": "SQL and NoSQL database connections",
            "icon": "database",
        },
        "filesystem": {
            "display_name": "File Systems",
            "description": "Local and remote file system access",
            "icon": "folder",
        },
        "knowledge_management": {
            "display_name": "Knowledge Management",
            "description": "Wikis, documentation, and knowledge bases",
            "icon": "book-open",
        },
        "api": {
            "display_name": "APIs & Services",
            "description": "REST APIs, webhooks, and external services",
            "icon": "link",
        },
        "monitoring": {
            "display_name": "Monitoring & Observability",
            "description": "Metrics, logs, and application monitoring",
            "icon": "activity",
        },
    }
    # Short-hand helpers
    def cfg(default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        base = {"required_env": [], "optional_env": [], "required_args": []}
        if default:
            base.update(default)
        return base

    official_servers: Dict[str, Any] = {
        "confluent-kafka": {
            "name": "Confluent Kafka MCP Server",
            "type": "kafka",
            "description": "Official Confluent MCP server for Kafka and Confluent Cloud REST APIs",
            "category": "messaging",
            "status": "official",
            "installation": {"method": "npm", "package": "@confluentinc/mcp-confluent"},
            "capabilities": [
                "kafka_cluster_management",
                "topic_management",
                "consumer_group_management",
                "confluent_cloud_api",
            ],
            "configuration": cfg({
                "required_env": [
                    "CONFLUENT_CLOUD_API_KEY",
                    "CONFLUENT_CLOUD_API_SECRET",
                    "KAFKA_BOOTSTRAP_SERVERS",
                ],
                "optional_env": [
                    "KAFKA_SECURITY_PROTOCOL",
                    "KAFKA_SASL_MECHANISM",
                ],
            }),
            "repository": "https://github.com/confluentinc/mcp-confluent",
        },
        "filesystem": {
            "name": "File System MCP Server",
            "type": "filesystem",
            "description": "Secure file system access with configurable allowed directories",
            "category": "filesystem",
            "status": "official",
            "installation": {"method": "npm", "package": "@modelcontextprotocol/server-filesystem"},
            "capabilities": [
                "file_read",
                "file_write",
                "directory_listing",
                "file_search",
            ],
            "configuration": cfg({"required_args": ["allowed_directories"]}),
            "repository": "https://github.com/modelcontextprotocol/servers",
        },
        "sqlite": {
            "name": "SQLite MCP Server",
            "type": "database",
            "description": "SQLite database interaction and business intelligence",
            "category": "database",
            "status": "official",
            "installation": {"method": "npm", "package": "@modelcontextprotocol/server-sqlite"},
            "capabilities": ["sql_query", "schema_inspection", "data_analysis"],
            "configuration": cfg({"required_args": ["database_path"]}),
            "repository": "https://github.com/modelcontextprotocol/servers",
        },
        "mssql": {
            "name": "Microsoft SQL Server MCP",
            "type": "database",
            "description": "MCP server for Microsoft SQL Server and Azure SQL",
            "category": "database",
            "status": "official",
            "installation": {
                "method": "manual",
                "instructions_url": "https://devblogs.microsoft.com/azure-sql/introducing-mssql-mcp-server/"
            },
            "capabilities": ["sql_query", "schema_inspection", "data_analysis"],
            "configuration": cfg({
                "required_env": ["MSSQL_CONNECTION_STRING"],
                "optional_env": ["MSSQL_TRUST_SERVER_CERTIFICATE"]
            }),
            "repository": "https://devblogs.microsoft.com/azure-sql/introducing-mssql-mcp-server/",
        },
        "atlassian-confluence": {
            "name": "Atlassian Confluence MCP Server",
            "type": "knowledge",
            "description": "Official Atlassian server for Confluence pages and Jira integration",
            "category": "knowledge_management",
            "status": "official",
            "installation": {"method": "remote", "endpoint": "https://api.atlassian.com/mcp"},
            "capabilities": ["confluence_search", "page_management", "jira_integration"],
            "configuration": cfg({
                "required_env": ["ATLASSIAN_API_TOKEN", "ATLASSIAN_DOMAIN", "ATLASSIAN_EMAIL"],
            }),
            "repository": "https://www.atlassian.com/platform/remote-mcp-server",
        },
    }

    community_servers: Dict[str, Any] = {
        "postgres": {
            "name": "PostgreSQL MCP Server",
            "type": "database",
            "description": "PostgreSQL database server with advanced query capabilities",
            "category": "database",
            "status": "community",
            "installation": {"method": "npm", "package": "postgres-mcp-server"},
            "capabilities": ["sql_query", "schema_management", "transaction_support"],
            "configuration": cfg({"required_env": ["POSTGRES_CONNECTION_STRING"]}),
            "repository": "https://github.com/mcp-postgres/postgres-mcp-server",
        },
        "oracle": {
            "name": "Oracle Database MCP Server",
            "type": "database",
            "description": "Oracle Database MCP server for querying Oracle databases",
            "category": "database",
            "status": "community",
            "installation": {
                "method": "manual",
                "instructions_url": "https://www.oracle.com/database/"
            },
            "capabilities": ["sql_query", "schema_inspection"],
            "configuration": cfg({
                "required_env": ["ORACLE_CONNECTION_STRING"],
                "optional_env": ["ORACLE_USER", "ORACLE_PASSWORD"]
            }),
            "repository": "https://www.oracle.com/database/",
        }
    }

    return {
        "official_servers": official_servers,
        "community_servers": community_servers,
        "categories": categories,
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
    }


@app.get("/api/v1/official-servers/registry")
async def get_official_servers():
    # For now, serve the built-in registry. Later this can read from /app/config/mcp_servers.yml
    return _default_official_registry()


@app.get("/api/v1/official-servers/categories")
async def official_server_categories():
    reg = _default_official_registry()
    return reg.get("categories", {})


@app.get("/api/v1/official-servers/category/{category}")
async def official_servers_by_category(category: str):
    reg = _default_official_registry()
    servers = reg.get("official_servers", {})
    # Return list for frontend convenience
    return [srv for srv in servers.values() if srv.get("category") == category]


@app.get("/api/v1/official-servers/server/{server_name}/config")
async def official_server_config(server_name: str):
    reg = _default_official_registry()
    server = reg.get("official_servers", {}).get(server_name) or reg.get("community_servers", {}).get(server_name)
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    return server


@app.get("/api/v1/official-servers/server/{server_name}/status")
async def official_server_status(server_name: str):
    reg = _default_official_registry()
    server = reg.get("official_servers", {}).get(server_name) or reg.get("community_servers", {}).get(server_name)
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    return {
        "server": server_name,
        "available": True,
        "installation_method": server.get("installation", {}).get("method"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/v1/official-servers/sync")
async def official_servers_sync():
    # No-op sync for local dev; returns current keys
    reg = _default_official_registry()
    return {
        "synced": list(reg.get("official_servers", {}).keys()),
        "updated": 0,
        "created": 0,
        "errors": [],
    }


@app.get("/api/v1/official-servers/recommendations")
async def official_servers_recommendations():
    reg = _default_official_registry()
    servers = list(reg.get("official_servers", {}).values())
    # Simple heuristic: first 2-3 items as recommendations
    return servers[:3]


@app.post("/api/v1/official-servers/server/{server_name}/install")
async def official_server_install(server_name: str, payload: Optional[Dict[str, Any]] = None):
    reg = _default_official_registry()
    server = reg.get("official_servers", {}).get(server_name) or reg.get("community_servers", {}).get(server_name)
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    # Minimal behavior: if postgres, register a database server pointing to local compose postgres
    if server_name == "postgres":
        # Compose-aware connection (from backend perspective, host=postgres, port=5432)
        req_cfg = (payload or {}).get("configuration") or {}
        requested_name = (payload or {}).get("name") or "postgres-local"
        safe_name = str(requested_name).strip().lower().replace(" ", "-")
        conn = (
            req_cfg.get("connection_string")
            or req_cfg.get("POSTGRES_CONNECTION_STRING")
            or "postgresql+psycopg://mcphub_pg:mcphub_pg_password@postgres:5432/mcphub_example"
        )
        with db_manager.get_session() as session:
            svc = McpServerService(session)
            # If it already exists, update; else create
            existing = svc.get_server_by_name(safe_name)
            if existing:
                existing.server_type = McpServerType.DATABASE
                existing.configuration = {"connection_string": conn}
                existing.description = existing.description or "Postgres MCP server"
                existing.status = McpServerStatus.INACTIVE
                session.commit()
                created = existing
            else:
                created = McpServer(
                    name=safe_name,
                    description="Postgres MCP server",
                    server_type=McpServerType.DATABASE,
                    configuration={"connection_string": conn},
                    status=McpServerStatus.INACTIVE,
                    is_official=False,
                )
                session.add(created)
                session.commit()
                session.refresh(created)
        return {
            "success": True,
            "message": f"Postgres MCP server registered as '{safe_name}'",
            "server": safe_name,
            "config": {"connection_string": conn},
        }

    # Handle MSSQL install: register a server pointing to a default MSSQL connection (placeholder)
    if server_name == "mssql":
        # Use payload override or placeholder suitable for Azure SQL/MSSQL
        cfg = (payload or {}).get("configuration") or {}
        requested_name = (payload or {}).get("name") or "mssql-local"
        safe_name = str(requested_name).strip().lower().replace(" ", "-")
        conn = cfg.get("connection_string") or cfg.get("MSSQL_CONNECTION_STRING") or \
            "mssql+pyodbc://sa:YourStrong!Passw0rd@mssql:1433/master?driver=ODBC+Driver+17+for+SQL+Server"
        with db_manager.get_session() as session:
            svc = McpServerService(session)
            existing = svc.get_server_by_name(safe_name)
            if existing:
                existing.server_type = McpServerType.DATABASE
                existing.configuration = {"connection_string": conn}
                existing.description = existing.description or "MSSQL/Azure SQL MCP server"
                existing.status = McpServerStatus.INACTIVE
                session.commit()
                created = existing
            else:
                created = McpServer(
                    name=safe_name,
                    description="MSSQL/Azure SQL MCP server",
                    server_type=McpServerType.DATABASE,
                    configuration={"connection_string": conn},
                    status=McpServerStatus.INACTIVE,
                    is_official=False,
                )
                session.add(created)
                session.commit()
                session.refresh(created)
        return {
            "success": True,
            "message": f"MSSQL MCP server registered as '{safe_name}'",
            "server": safe_name,
            "config": {"connection_string": conn},
        }

    # Handle Oracle install: register a server pointing to a default Oracle connection (placeholder)
    if server_name == "oracle":
        cfg = (payload or {}).get("configuration") or {}
        requested_name = (payload or {}).get("name") or "oracle-local"
        safe_name = str(requested_name).strip().lower().replace(" ", "-")
        # Example DSN; users should customize to their env
        conn = cfg.get("connection_string") or cfg.get("ORACLE_CONNECTION_STRING") or \
            "oracle+cx_oracle://system:oracle@oracle-db:1521/ORCLCDB"
        with db_manager.get_session() as session:
            svc = McpServerService(session)
            existing = svc.get_server_by_name(safe_name)
            if existing:
                existing.server_type = McpServerType.DATABASE
                existing.configuration = {"connection_string": conn}
                existing.description = existing.description or "Oracle DB MCP server"
                existing.status = McpServerStatus.INACTIVE
                session.commit()
                created = existing
            else:
                created = McpServer(
                    name=safe_name,
                    description="Oracle DB MCP server",
                    server_type=McpServerType.DATABASE,
                    configuration={"connection_string": conn},
                    status=McpServerStatus.INACTIVE,
                    is_official=False,
                )
                session.add(created)
                session.commit()
                session.refresh(created)
        return {
            "success": True,
            "message": f"Oracle MCP server registered as '{safe_name}'",
            "server": safe_name,
            "config": {"connection_string": conn},
        }

    # Default stub for other servers
    return {
        "success": True,
        "message": f"Installation initiated for '{server_name}'",
        "server": server_name,
        "config": payload or {},
    }


@app.get("/api/v1/official-servers/installation-guide/{server_name}")
async def official_server_installation_guide(server_name: str):
    reg = _default_official_registry()
    server = reg.get("official_servers", {}).get(server_name) or reg.get("community_servers", {}).get(server_name)
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    inst = (server or {}).get("installation", {})
    return {
        "server": server_name,
        "name": server.get("name"),
        "method": inst.get("method"),
        "package": inst.get("package"),
        "instructions_url": inst.get("instructions_url"),
        "repository": server.get("repository"),
        "required_env": (server.get("configuration") or {}).get("required_env", []),
        "required_args": (server.get("configuration") or {}).get("required_args", []),
    }


@app.post("/api/v1/official-servers/server/{server_name}/test-connection")
async def official_server_test_connection(server_name: str, payload: Optional[Dict[str, Any]] = None):
    """
    Test database connection for an official server type (postgres, mssql, oracle).

    Accepts optional payload with:
    - name: if provided and matches an existing server, updates its status ACTIVE/ERROR
    - configuration.connection_string: connection string to test; if omitted, uses sensible defaults
    Returns JSON with ok, db_type, duration_ms, and optional error.
    """
    reg = _default_official_registry()
    server = reg.get("official_servers", {}).get(server_name) or reg.get("community_servers", {}).get(server_name)
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    cfg = (payload or {}).get("configuration") or {}
    requested_name = (payload or {}).get("name")
    # Build connection string fallbacks similar to install endpoint
    conn: Optional[str] = None
    db_type = server_name.lower()
    if db_type == "postgres":
        conn = cfg.get("connection_string") or cfg.get("POSTGRES_CONNECTION_STRING") or \
            "postgresql+psycopg://mcphub_pg:mcphub_pg_password@postgres:5432/mcphub_example"
        test_sql = "SELECT 1"
    elif db_type == "mssql":
        conn = cfg.get("connection_string") or cfg.get("MSSQL_CONNECTION_STRING") or \
            "mssql+pyodbc://sa:YourStrong!Passw0rd@mssql:1433/master?driver=ODBC+Driver+17+for+SQL+Server"
        test_sql = "SELECT 1"
    elif db_type == "oracle":
        conn = cfg.get("connection_string") or cfg.get("ORACLE_CONNECTION_STRING") or \
            "oracle+cx_oracle://system:oracle@oracle-db:1521/ORCLCDB"
        test_sql = "SELECT 1 FROM dual"
    else:
        raise HTTPException(status_code=400, detail="Test connection supported only for database servers")

    from sqlalchemy import create_engine, text as sql_text
    import time

    start = time.perf_counter()
    ok = False
    error_msg: Optional[str] = None
    try:
        engine = create_engine(conn, pool_pre_ping=True, future=True)
        with engine.connect() as con:
            con.execute(sql_text(test_sql))
        ok = True
    except Exception as e:
        error_msg = str(e)
        ok = False
    finally:
        try:
            engine.dispose()
        except Exception:
            pass
    duration_ms = int((time.perf_counter() - start) * 1000)

    # Optionally update an existing server with the provided name
    if requested_name:
        safe_name = str(requested_name).strip().lower().replace(" ", "-")
        with db_manager.get_session() as session:
            svc = McpServerService(session)
            existing = svc.get_server_by_name(safe_name)
            if existing:
                now_ts = datetime.now(timezone.utc)
                existing.last_health_ok = ok
                existing.last_health_check_at = now_ts
                existing.status = McpServerStatus.ACTIVE if ok else McpServerStatus.ERROR
                session.commit()

    result: Dict[str, Any] = {
        "ok": ok,
        "db_type": db_type,
        "duration_ms": duration_ms,
    }
    if error_msg:
        result["error"] = error_msg
    return result


def _ensure_safe_subpath(base: Path, user_path: str) -> Path:
    """Resolve user_path under base and ensure it doesn't escape base directory."""
    candidate = (base / user_path).resolve()
    base_resolved = base.resolve()
    if not str(candidate).startswith(str(base_resolved)):
        raise HTTPException(status_code=400, detail="Path escapes base directory")
    return candidate


@app.post("/api/v1/mcp/{server_id}/invoke")
async def mcp_invoke(server_id: int, payload: Dict[str, Any] = Body(...)):
    """
    Invoke a simple action against a specific MCP server.

    Supported actions by server_type:
    - file/filesystem: actions 'list' (args: {path}) and 'read' (args: {path}) under configured base_path
    - api: actions 'get' (args: {path?, headers?}) and 'post' (args: {path?, headers?, body?}) against endpoint_url
    Other types return 501 for now.
    """
    action = (payload or {}).get("action")
    args = (payload or {}).get("args") or {}
    if not action or not isinstance(action, str):
        raise HTTPException(status_code=400, detail="Missing or invalid 'action'")

    with db_manager.get_session() as session:
        svc = McpServerService(session)
        server = svc.get_server(server_id)
        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        # Normalize server type to a lowercase string, handling Enum values
        try:
            from enum import Enum
            if isinstance(server.server_type, Enum):
                st = str(server.server_type.value).lower()
            else:
                st = str(server.server_type).lower()
        except Exception:
            st = str(server.server_type).lower()
        # Normalize variants
        if st in ("file", "filesystem"):
            base_path = (server.configuration or {}).get("base_path")
            if not base_path:
                raise HTTPException(status_code=400, detail="Server missing base_path configuration")
            base = Path(base_path)
            # Normalize incoming path: handle Windows-style backslashes and leading slashes
            req_path_raw = str(args.get("path") or ".")
            req_path_norm = req_path_raw.strip().replace("\\", "/")
            # Treat absolute-like paths as relative to base by stripping leading '/'
            while req_path_norm.startswith("/"):
                req_path_norm = req_path_norm[1:] or "."
            req_path = req_path_norm or "."
            target = _ensure_safe_subpath(base, req_path)
            if action == "list":
                if not target.exists() or not target.is_dir():
                    raise HTTPException(status_code=400, detail="Directory not found")
                items: List[Dict[str, Any]] = []
                for entry in target.iterdir():
                    items.append({
                        "name": entry.name,
                        "type": "dir" if entry.is_dir() else "file",
                        "size": entry.stat().st_size if entry.is_file() else None,
                    })
                await svc._log_server_event(server.id, 'INFO', f"list {req_path}", {"operation": "invoke", "action": action})
                return {"ok": True, "data": {"items": items, "path": str(target)}}
            elif action == "read":
                if not target.exists() or not target.is_file():
                    raise HTTPException(status_code=400, detail="File not found")
                try:
                    # Limit file size read to e.g., 1MB to avoid huge payloads
                    content = target.read_text(encoding="utf-8", errors="replace")
                    if len(content) > 1_000_000:
                        content = content[:1_000_000] + "\n... [truncated]"
                except Exception:
                    # Fallback to binary read and hex length if cannot decode
                    b = target.read_bytes()
                    content = f"<binary> {len(b)} bytes"
                await svc._log_server_event(server.id, 'INFO', f"read {req_path}", {"operation": "invoke", "action": action})
                return {"ok": True, "data": {"path": str(target), "content": content}}
            else:
                raise HTTPException(status_code=400, detail="Unsupported action for file server")

        elif st == "api":
            base_url = server.endpoint_url
            if not base_url:
                raise HTTPException(status_code=400, detail="Server missing endpoint_url")
            rel_path = args.get("path") or ""
            headers = args.get("headers") or {}
            url = urljoin(base_url if base_url.endswith('/') else base_url + '/', str(rel_path)) if rel_path else base_url
            timeout = server.timeout_seconds
            try:
                async with httpx.AsyncClient(timeout=timeout, verify=server.use_ssl) as client:
                    if action == "get":
                        resp = await client.get(url, headers=headers)
                    elif action == "post":
                        body = args.get("body")
                        # Auto JSON if dict, otherwise send as text
                        if isinstance(body, (dict, list)):
                            resp = await client.post(url, headers={**headers, "Content-Type": "application/json"}, json=body)
                        else:
                            text_body = body if isinstance(body, str) else (json.dumps(body) if body is not None else "")
                            resp = await client.post(url, headers=headers, content=text_body)
                    else:
                        raise HTTPException(status_code=400, detail="Unsupported action for api server")
            except httpx.HTTPError as e:
                raise HTTPException(status_code=502, detail=f"HTTP error: {e}")

            # Try to decode JSON, fallback to text
            data: Any
            try:
                data = resp.json()
            except Exception:
                data = resp.text
            await svc._log_server_event(server.id, 'INFO', f"{action} {rel_path}", {"operation": "invoke", "action": action, "duration_ms": None})
            return {
                "ok": True,
                "data": {
                    "status": resp.status_code,
                    "headers": dict(resp.headers),
                    "body": data,
                    "url": url,
                }
            }

        elif st == "database":
            # Minimal database invoke: expect postgres for now with action 'query'
            cfg = server.configuration or {}
            conn_str = (
                cfg.get("connection_string")
                or cfg.get("postgres_connection_string")
                or cfg.get("POSTGRES_CONNECTION_STRING")
            )
            if not conn_str:
                # Compose from parts if provided
                host = cfg.get("host") or "postgres"
                port = int(cfg.get("port") or 5432)
                db = cfg.get("database") or cfg.get("dbname") or "mcphub_example"
                user = cfg.get("user") or "mcphub_pg"
                password = cfg.get("password") or "mcphub_pg_password"
                conn_str = f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db}"

            if action != "query":
                raise HTTPException(status_code=400, detail="Unsupported action for database server")
            sql = args.get("sql")
            if not sql or not isinstance(sql, str):
                raise HTTPException(status_code=400, detail="Missing 'sql' string in args")

            # Enforce read-only SQL (basic guard): allow SELECT/CTE only and single statement
            def _is_read_only_select(q: str) -> bool:
                import re
                # remove leading comments and whitespace
                qn = re.sub(r"^\s*(--.*?$|/\*.*?\*/)*", "", q, flags=re.DOTALL | re.MULTILINE)
                qn = qn.strip().strip(";")
                if not qn:
                    return False
                # single statement check (no stray semicolons)
                if ";" in qn:
                    return False
                # allow WITH ... SELECT ... or SELECT ...
                return bool(re.match(r"^(with\s+.*?select|select)\b", qn, flags=re.IGNORECASE | re.DOTALL))

            if not _is_read_only_select(sql):
                raise HTTPException(status_code=400, detail="Only read-only SELECT queries are allowed")

            # Run query using SQLAlchemy + psycopg format URL
            try:
                from sqlalchemy import create_engine, text
                engine = create_engine(conn_str, pool_pre_ping=True, future=True)
                with engine.connect() as conn:
                    result = conn.execute(text(sql))
                    if result.returns_rows:
                        rows = [dict(r._mapping) for r in result]
                        data = {"rows": rows, "rowcount": len(rows)}
                    else:
                        data = {"rowcount": result.rowcount}
                await svc._log_server_event(server.id, 'INFO', 'query', {"operation": "invoke", "action": action})
                return {"ok": True, "data": data}
            except Exception as e:
                raise HTTPException(status_code=502, detail=f"DB error: {e}")

        else:
            # Not implemented yet for other types (kafka, database, etc.)
            raise HTTPException(status_code=501, detail=f"Interactive invoke not implemented for type '{st}'")


async def _periodic_health_scan():
    while True:
        try:
            with db_manager.get_session() as session:
                svc = McpServerService(session)
                servers = svc.get_servers()
                for server in servers:
                    now_ts = datetime.now(timezone.utc)
                    if server.last_health_check_at:
                        # Normalize potential naive datetime from DB to UTC to avoid subtraction errors
                        last_check = server.last_health_check_at
                        if last_check.tzinfo is None:
                            last_check = last_check.replace(tzinfo=timezone.utc)
                        elapsed = (now_ts - last_check).total_seconds()
                        if elapsed < server.health_check_interval:
                            continue
                    healthy = await svc._health_check(server)
                    server.last_health_ok = healthy
                    server.last_health_check_at = now_ts
                    if healthy and server.status != McpServerStatus.ACTIVE:
                        server.status = McpServerStatus.ACTIVE
                    if not healthy and server.status == McpServerStatus.ACTIVE:
                        server.status = McpServerStatus.ERROR
                session.commit()
        except Exception as e:
            print(f"[scheduler] Health scan error: {e}")
        await asyncio.sleep(HEALTH_SCAN_INTERVAL_SECONDS)


# Startup/shutdown handled by lifespan above


# --- Minimal local auth for first-admin bootstrap ---
# Allow overriding the auth data directory (useful outside containers/Windows)
DATA_DIR = Path(os.getenv("AUTH_DATA_DIR", "/app/data"))
AUTH_STORE_PATH = DATA_DIR / "auth.json"
SESSION_TTL_SECONDS = 3600


def _read_auth_store() -> Dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if AUTH_STORE_PATH.exists():
        try:
            return json.loads(AUTH_STORE_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _write_auth_store(data: Dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    AUTH_STORE_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


@app.get("/api/v1/auth/status")
async def auth_status():
    store = _read_auth_store()
    setup_required = not bool(store.get("admin"))
    return {"setup_required": setup_required}


@app.post("/api/v1/auth/setup")
async def auth_setup(payload: Dict[str, Any]):
    store = _read_auth_store()
    if store.get("admin"):
        raise HTTPException(status_code=409, detail="Already initialized")
    email = (payload or {}).get("email") or (payload or {}).get("username")
    password = (payload or {}).get("password")
    display_name = (payload or {}).get("display_name") or (payload or {}).get("name") or "Administrator"
    if not email or not password:
        raise HTTPException(status_code=400, detail="Missing email or password")
    store["admin"] = {
        "email": email,
        "password_hash": _hash_password(password),
        "display_name": display_name,
        # Minimal group/role bootstrap so Admin UI can be unlocked
        "groups": ["Administrators"],
        "roles": ["admin"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _write_auth_store(store)
    return {"message": "Admin created"}


@app.post("/api/v1/auth/login")
async def auth_login(payload: Dict[str, Any]):
    store = _read_auth_store()
    admin = store.get("admin")
    if not admin:
        raise HTTPException(status_code=400, detail="Setup required")
    email = (payload or {}).get("email") or (payload or {}).get("username")
    password = (payload or {}).get("password")
    if not email or not password:
        raise HTTPException(status_code=400, detail="Missing email or password")
    if email != admin.get("email") or _hash_password(password) != admin.get("password_hash"):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = f"local:{email}"
    return {"token": token, "access_token": token, "token_type": "bearer"}


@app.get("/api/v1/auth/me")
async def auth_me(Authorization: Optional[str] = Header(default=None)):
    if not Authorization or not Authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    token = Authorization.split(" ", 1)[1]
    if not token.startswith("local:"):
        raise HTTPException(status_code=401, detail="Unsupported token")
    email = token.split(":", 1)[1]
    store = _read_auth_store()
    admin = store.get("admin") or {}
    is_admin = email == admin.get("email")
    groups = admin.get("groups", []) if is_admin else []
    roles = admin.get("roles", []) if is_admin else []
    display_name = admin.get("display_name") if is_admin else email
    return {
        "subject": email,
        "principal_type": "user",
        "email": email,
        "name": display_name or email,
        "scopes": ["demo.read"],
        "roles": roles,
        "groups": groups,
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)