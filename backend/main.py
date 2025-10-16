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

from fastapi import FastAPI, Header, HTTPException, Response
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


@app.get("/api/v1/official-servers/registry")
async def get_official_servers():
    return {
        "categories": [],
        "servers": [],
    "last_updated": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
    }


async def _periodic_health_scan():
    while True:
        try:
            with db_manager.get_session() as session:
                svc = McpServerService(session)
                servers = svc.get_servers()
                for server in servers:
                    now_ts = datetime.now(timezone.utc)
                    if server.last_health_check_at:
                        elapsed = (now_ts - server.last_health_check_at).total_seconds()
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
DATA_DIR = Path("/app/data")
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
    return {
        "subject": email,
        "principal_type": "user",
        "email": email,
        "name": email,
        "scopes": ["demo.read"],
        "roles": [],
        "groups": [],
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)