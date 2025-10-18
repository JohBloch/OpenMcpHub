import re
from typing import Any, Dict, List, Optional

from sqlmodel import Session
from sqlalchemy import create_engine, text as sql_text

from services.mcp_service import McpServerService
from services.qa_service import QaService
from .base import BaseHandler


class CountByNameHandler(BaseHandler):
    """Handle questions like 'Hvor mange hedder Ole?' or 'How many are named Ole?'"""

    patterns = [
        # Danish variants
        re.compile(r"\b(hvormange|hvor\s+mange)\b.*\b(hedder|der\s+hedder)\s+(?P<name>[\wÆØÅæøå]+)\b\??", re.IGNORECASE),
        re.compile(r"\b(hvormange|hvor\s+mange)\b.*\b(har\s+)?(fornavn|navn)\s+(?P<name>[\wÆØÅæøå]+)\b\??", re.IGNORECASE),
        re.compile(r"\b(hvormange|hvor\s+mange)\b.*\bmed\s+navnet\s+(?P<name>[\wÆØÅæøå]+)\b\??", re.IGNORECASE),
        # English variants
        re.compile(r"\bhow\s+many\s+(are\s+named|named)\s+(?P<name>[\w]+)\b\??", re.IGNORECASE),
    ]

    # Common name columns used in our generic config
    name_columns = [
        "full_name", "name",
        "first_name", "firstname", "given_name", "givenname", "fornavn",
        "last_name", "lastname", "surname", "efternavn", "middle_name"
    ]

    def can_handle(self, question: str) -> Optional[Dict[str, Any]]:
        q = (question or '').strip()
        if not q:
            return None
        for pat in self.patterns:
            m = pat.search(q)
            if m:
                return {"intent": "count_by_name", "person_name": m.group('name'), "question": q}
        return None

    def execute(self, ctx: Dict[str, Any], payload: Dict[str, Any], session: Session, svc: McpServerService) -> Dict[str, Any]:
        person_name: str = ctx.get("person_name")
        server_name = (payload or {}).get("server_name")

        db_servers = QaService.list_database_servers(session, svc, server_name)
        searched: List[str] = []
        errors: List[str] = []
        results: List[Dict[str, Any]] = []
        grand_total = 0

        # Prefer schema catalog to enumerate candidate tables and name columns
        from sqlmodel import select
        from models.sqlmodel_models import CatalogSource, CatalogTable, CatalogColumn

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

            try:
                engine = create_engine(conn_str, pool_pre_ping=True, future=True)
            except Exception as e:
                errors.append(f"{s.name}: {e}")
                continue

            server_total = 0
            try:
                cat_src_row = session.execute(select(CatalogSource).where(CatalogSource.server_id == s.id)).first()
                tables: List[CatalogTable] = []
                candidates: List[Dict[str, Any]] = []
                if cat_src_row:
                    tstmt = select(CatalogTable).where(CatalogTable.source_id == cat_src_row[0].id)
                    tables = [r[0] for r in session.execute(tstmt).all()]
                    for t in tables:
                        cstmt = select(CatalogColumn).where(CatalogColumn.table_id == t.id)
                        cols = [r[0] for r in session.execute(cstmt).all()]
                        col_names = [c.name for c in cols if c.name]
                        name_cols = [c for c in col_names if c.lower() in [x.lower() for x in self.name_columns]]
                        if name_cols:
                            candidates.append({"schema": t.schema, "table": t.name, "name_cols": name_cols})

                # If no catalog, skip rather than probing blindly
                if not candidates:
                    continue

                # Execute counts per table and sum
                name_lower = person_name.lower()
                for cnd in candidates:
                    tbl = f"{cnd['schema']}.{cnd['table']}" if cnd.get("schema") else cnd["table"]
                    where_parts = [f"LOWER({col}) = :name_lower" for col in cnd["name_cols"]]
                    where_sql = " OR ".join(where_parts)
                    sql = f"SELECT COUNT(*) AS cnt FROM {tbl} WHERE ({where_sql})"
                    try:
                        with engine.connect() as con:
                            cnt = con.execute(sql_text(sql), {"name_lower": name_lower}).scalar() or 0
                        if cnt:
                            results.append({
                                "server": s.name,
                                "table": cnd["table"],
                                "schema": cnd.get("schema"),
                                "row_count": int(cnt),
                            })
                            server_total += int(cnt)
                    except Exception as qe:
                        errors.append(f"{s.name}.{tbl}: {qe}")

            finally:
                try:
                    engine.dispose()
                except Exception:
                    pass

            if server_total:
                grand_total += server_total

        if grand_total == 0 and not errors:
            return {
                "answered": False,
                "reason": "No matches found",
                "question": ctx.get("question"),
                "searched_servers": searched,
                "errors": errors,
            }

        answer_text = f"Der er {grand_total} der hedder {person_name}."
        return {
            "answered": True,
            "question": ctx.get("question"),
            "intent": "count_by_name",
            "total": grand_total,
            "details": results,
            "answer_text": answer_text,
            "searched_servers": searched,
            "errors": errors,
        }
