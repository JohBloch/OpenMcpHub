import re
from typing import Any, Dict, List, Optional, Tuple

from sqlmodel import Session
from sqlalchemy import create_engine, text as sql_text
from sqlalchemy import inspect as sa_inspect

from services.mcp_service import McpServerService
from services.qa_service import QaService
from .base import BaseHandler


class CountRowsHandler(BaseHandler):
    """Handle questions like 'Hvor mange rækker er der i contacts' or 'Antal rækker i schema.table'."""

    # Precompile regex patterns (Danish + English variants)
    patterns = [
        re.compile(r"\b(hvor\s+mange\s+r[æa]kker\s+(er\s+der\s+i|har)\s+)(?P<table>[\w\.\_]+)\b", re.IGNORECASE),
        re.compile(r"\b(antal\s+r[æa]kker\s+i\s+)(?P<table>[\w\.\_]+)\b", re.IGNORECASE),
        re.compile(r"\bcount\s+(rows|records)\s+(in|of)\s+(?P<table>[\w\.\_]+)\b", re.IGNORECASE),
        re.compile(r"\bhow\s+many\s+(rows|records)\s+(are\s+there\s+in|does)\s+(?P<table>[\w\.\_]+)\b", re.IGNORECASE),
    ]

    def can_handle(self, question: str) -> Optional[Dict[str, Any]]:
        q = (question or '').strip()
        if not q:
            return None
        for pat in self.patterns:
            m = pat.search(q)
            if m:
                raw = m.group('table')
                schema, table = self._split_table(raw)
                return {"intent": "count_rows", "schema": schema, "table": table}
        return None

    def execute(self, ctx: Dict[str, Any], payload: Dict[str, Any], session: Session, svc: McpServerService) -> Dict[str, Any]:
        schema: Optional[str] = ctx.get("schema")
        table: str = ctx.get("table")
        server_name = (payload or {}).get("server_name")

        db_servers = QaService.list_database_servers(session, svc, server_name)
        results: List[Dict[str, Any]] = []
        errors: List[str] = []
        searched: List[str] = []

        # Helper: gather known tables (schema, name) from catalog or inspector
        from sqlmodel import select
        from models.sqlmodel_models import CatalogSource, CatalogTable

        for s in db_servers:
            cfg = s.configuration or {}
            conn_str = (
                cfg.get("connection_string")
                or cfg.get("postgres_connection_string")
                or cfg.get("POSTGRES_CONNECTION_STRING")
            )
            if not conn_str:
                continue
            searched.append(s.name)
            engine = None
            try:
                engine = create_engine(conn_str, pool_pre_ping=True, future=True)
                target_schema, target_table = self._resolve_table(session, engine, s.id, schema, table)
                if not target_table:
                    continue
                full_name = self._quote_identifier(engine, target_schema, target_table)
                with engine.connect() as con:
                    row_count = con.execute(sql_text(f"SELECT COUNT(*) AS row_count FROM {full_name}"))
                    count_val = None
                    try:
                        count_val = row_count.scalar()
                    except Exception:
                        # Fallback for drivers returning row mapping
                        r = row_count.fetchone()
                        if r is not None:
                            count_val = list(r)[0]
                results.append({
                    "server": s.name,
                    "table": f"{target_schema}.{target_table}" if target_schema else target_table,
                    "row_count": int(count_val or 0),
                })
                # Do not break; report for all matching servers
            except Exception as e:
                errors.append(f"{s.name}: {e}")
            finally:
                try:
                    if engine:
                        engine.dispose()
                except Exception:
                    pass

        if not results:
            reason = "Table not found" if not errors else "Errors occurred"
            return {
                "answered": False,
                "reason": reason,
                "question": ctx.get("question"),
                "searched_servers": searched,
                "errors": errors,
            }

        # Compose a concise answer
        first = results[0]
        extra = len(results) - 1
        if extra > 0:
            answer_text = f"{first['table']} har {first['row_count']} rækker på {first['server']} (+{extra} flere servere)."
        else:
            answer_text = f"{first['table']} har {first['row_count']} rækker på {first['server']}."

        return {
            "answered": True,
            "question": ctx.get("question"),
            "intent": "count_rows",
            "answers": results,
            "answer_text": answer_text,
            "searched_servers": searched,
            "errors": errors,
        }

    # --- helpers ---
    @staticmethod
    def _split_table(raw: str) -> Tuple[Optional[str], str]:
        parts = raw.split(".")
        if len(parts) == 2:
            return parts[0], parts[1]
        return None, raw

    @staticmethod
    def _quote_identifier(engine, schema: Optional[str], table: str) -> str:
        prep = engine.dialect.identifier_preparer
        if schema:
            return f"{prep.quote(schema)}.{prep.quote(table)}"
        return prep.quote(table)

    @staticmethod
    def _resolve_table(session: Session, engine, server_id: int, schema: Optional[str], table: str) -> Tuple[Optional[str], Optional[str]]:
        """Validate requested table against catalog or inspector; return (schema, table) if found."""
        from sqlmodel import select
        from models.sqlmodel_models import CatalogSource, CatalogTable
        t_lower = table.lower()
        # Try catalog first
        cat_src = session.execute(select(CatalogSource).where(CatalogSource.server_id == server_id)).first()
        if cat_src:
            tstmt = select(CatalogTable).where(CatalogTable.source_id == cat_src[0].id)
            for r in session.execute(tstmt).all():
                ct: CatalogTable = r[0]
                if schema and ct.schema and ct.schema.lower() != schema.lower():
                    continue
                if ct.name and ct.name.lower() == t_lower:
                    return ct.schema, ct.name
        # Fallback to inspector
        insp = sa_inspect(engine)
        try:
            schemas = []
            try:
                schemas = insp.get_schema_names()
            except Exception:
                schemas = [schema] if schema else [None]
            for schm in (schemas or [None]):
                try:
                    names = insp.get_table_names(schema=schm)
                except Exception:
                    names = []
                for nm in names:
                    if nm and nm.lower() == t_lower and (not schema or (schm and schm.lower() == schema.lower())):
                        return schm, nm
        except Exception:
            pass
        return None, None
