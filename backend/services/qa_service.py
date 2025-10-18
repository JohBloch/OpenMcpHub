from typing import Any, Dict, List, Optional
from enum import Enum as _Enum

from sqlmodel import Session

from db_core import db_manager
from services.mcp_service import McpServerService


class QaService:
    """Routes natural language questions to specialized handlers."""

    def __init__(self) -> None:
        # Lazy import handlers to avoid circulars
        from qa.handlers.generic import GenericQaHandler
        from qa.handlers.email_lookup import EmailLookupHandler
        from qa.handlers.email_length import EmailLengthHandler
        from qa.handlers.count_rows import CountRowsHandler
        from qa.handlers.count_by_name import CountByNameHandler
        # Prioritize specialized handlers before the generic one to avoid generic capturing specific intents
        self.handlers = [
            CountByNameHandler(),
            CountRowsHandler(),
            EmailLookupHandler(),
            EmailLengthHandler(),
            GenericQaHandler(),  # Config-driven generic handler last
        ]

    def answer(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        question = str((payload or {}).get("question") or "").strip()
        if not question:
            return {"answered": False, "reason": "Missing 'question'"}

        # First pass: find a handler that can handle this question
        ctx: Dict[str, Any] = {"question": question}
        chosen = None
        for h in self.handlers:
            extra = h.can_handle(question)
            if extra:
                ctx.update(extra)
                chosen = h
                break

        if not chosen:
            # MCP fallback: try a safe, read-only best-effort query across cataloged tables
            try:
                with db_manager.get_session() as session:
                    svc = McpServerService(session)
                    fallback = self._mcp_fallback(session, svc, payload, question)
                    if fallback:
                        return fallback
            except Exception as _:
                pass
            return {"answered": False, "reason": "Unsupported question pattern", "question": question}

        # Execute using a DB session
        with db_manager.get_session() as session:
            svc = McpServerService(session)
            return chosen.execute(ctx, payload, session, svc)

    # ---- shared helpers for handlers ----
    @staticmethod
    def list_database_servers(session: Session, svc: McpServerService, only_name: Optional[str] = None):
        servers = svc.get_servers()
        def _stype_lower(sobj) -> str:
            try:
                st = sobj.server_type
                if isinstance(st, _Enum):
                    return str(st.value).lower()
                return str(st).lower()
            except Exception:
                return str(getattr(sobj, 'server_type', '')).lower()
        db_servers = [s for s in servers if _stype_lower(s) == "database"]
        if only_name:
            db_servers = [s for s in db_servers if s.name == only_name]
        return db_servers

    @staticmethod
    def find_emails_for_name(session: Session, db_servers, name: str, limit: int = 5):
        from sqlalchemy import create_engine, text as sql_text
        from sqlalchemy import inspect as sa_inspect
        from sqlmodel import select
        from models.sqlmodel_models import CatalogSource, CatalogTable, CatalogColumn
        results: List[Dict[str, Any]] = []
        errors: List[str] = []
        searched: List[str] = []
        name_like = f"%{name.lower()}%"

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

                # Prefer catalog if present
                cat_stmt = select(CatalogSource).where(CatalogSource.server_id == s.id)
                cat_src = session.execute(cat_stmt).first()
                candidates = []
                if cat_src:
                    # Load tables and columns from catalog
                    tstmt = select(CatalogTable).where(CatalogTable.source_id == cat_src[0].id)
                    tables = [r[0] for r in session.execute(tstmt).all()]
                    for t in tables:
                        cstmt = select(CatalogColumn).where(CatalogColumn.table_id == t.id)
                        cols = [r[0] for r in session.execute(cstmt).all()]
                        col_names = [c.name for c in cols if c.name]
                        if not col_names:
                            continue
                        email_cols = [c for c in col_names if "email" in c.lower()]
                        name_cols = [
                            c for c in col_names
                            if c.lower() in ("name", "full_name", "firstname", "first_name", "lastname", "last_name")
                        ]
                        if email_cols and name_cols:
                            candidates.append({
                                "table": t.name,
                                "schema": t.schema,
                                "email_col": email_cols[0],
                                "name_cols": name_cols,
                            })

                # Fallback to live inspection if no catalog candidates
                if not candidates:
                    insp = sa_inspect(engine)
                    tables = []
                    try:
                        tables = insp.get_table_names()
                    except Exception:
                        pass
                    preferred_tables = [
                        t for t in tables if any(k in t.lower() for k in ("user", "person", "employee", "contact"))
                    ] or tables
                    for t in preferred_tables:
                        try:
                            cols = insp.get_columns(t)
                        except Exception:
                            cols = []
                        col_names = [c.get("name") for c in cols]
                        if not col_names:
                            continue
                        email_cols = [c for c in col_names if c and "email" in c.lower()]
                        name_cols = [
                            c for c in col_names
                            if c and c.lower() in ("name", "full_name", "firstname", "first_name", "lastname", "last_name")
                        ]
                        if email_cols and name_cols:
                            candidates.append({
                                "table": t,
                                "schema": None,
                                "email_col": email_cols[0],
                                "name_cols": name_cols,
                            })

                # Execute queries using candidates
                for cnd in candidates:
                    tbl = f"{cnd['schema']}.{cnd['table']}" if cnd.get("schema") else cnd["table"]
                    email_col = cnd["email_col"]
                    where_parts = [f"LOWER({c}) LIKE :name_like" for c in cnd["name_cols"]]
                    where_sql = " OR ".join(where_parts)
                    sql = f"SELECT {', '.join(cnd['name_cols'] + [email_col])} FROM {tbl} WHERE ({where_sql}) AND {email_col} IS NOT NULL LIMIT :limit"
                    with engine.connect() as con:
                        rows = con.execute(sql_text(sql), {"name_like": name_like, "limit": limit}).fetchall()
                        for r in rows:
                            rec = dict(r._mapping)
                            out = {
                                "server": s.name,
                                "table": cnd["table"],
                                "email": rec.get(email_col),
                                "name": None,
                            }
                            for cand in ("full_name", "name", "first_name", "firstname"):
                                if cand in rec and rec[cand]:
                                    out["name"] = rec[cand]
                                    break
                            if not out["name"]:
                                first = rec.get("first_name") or rec.get("firstname")
                                last = rec.get("last_name") or rec.get("lastname")
                                if first or last:
                                    out["name"] = " ".join([p for p in [first, last] if p]) or None
                            results.append(out)
                    if results:
                        break
            except Exception as e:
                errors.append(f"{s.name}: {e}")
            finally:
                try:
                    if engine:
                        engine.dispose()
                except Exception:
                    pass
            if results:
                break

        return results, searched, errors

    # ---- MCP fallback implementation ----
    def _mcp_fallback(self, session: Session, svc: McpServerService, payload: Dict[str, Any], question: str) -> Optional[Dict[str, Any]]:
        """Best-effort, read-only fallback using schema catalog. Tries to find tables/columns whose text contains tokens from the question.
        Returns an answer dict if something meaningful is found, else None.
        """
    from sqlmodel import select
    from models.sqlmodel_models import CatalogSource, CatalogTable, CatalogColumn
        from sqlalchemy import create_engine, text as sql_text
        import re

        # Select target servers (database only)
        server_name = (payload or {}).get("server_name")
        db_servers = self.list_database_servers(session, svc, server_name)
        if not db_servers:
            return None

        # Extract lowercase tokens (words >= 3 chars) from the question
        tokens = [t.lower() for t in re.findall(r"[\wÆØÅæøå]+", question) if len(t) >= 3]
        if not tokens:
            return None

        # Detect if the question is name-related to narrow columns
        name_like_question = bool(re.search(r"\b(hedder|fornavn|navn|named|name)\b", question, flags=re.IGNORECASE))
        preferred_name_cols = {"full_name", "name", "first_name", "firstname", "given_name", "givenname", "fornavn", "last_name", "lastname", "surname", "efternavn"}

        # Schemas to skip (system schemas)
        system_schemas = {"information_schema", "pg_catalog", "pg_toast"}

        searched = []
        errors: List[str] = []
        answers: List[Dict[str, Any]] = []
        max_tables = 5
        max_cols_per_table = 2
        row_limit = int((payload or {}).get("limit") or 5)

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

            # Load catalog for this server
            cat_src_row = session.execute(select(CatalogSource).where(CatalogSource.server_id == s.id)).first()
            if not cat_src_row:
                continue
            tstmt = select(CatalogTable).where(CatalogTable.source_id == cat_src_row[0].id)
            all_tables = [r[0] for r in session.execute(tstmt).all()]
            # Exclude system schemas, prefer public and user schemas
            tables = [t for t in all_tables if (t.schema or "public").lower() not in system_schemas][:max_tables]

            try:
                engine = create_engine(conn_str, pool_pre_ping=True, future=True)
            except Exception as e:
                errors.append(f"{s.name}: {e}")
                continue

            try:
                for t in tables:
                    cstmt = select(CatalogColumn).where(CatalogColumn.table_id == t.id)
                    cols = [r[0] for r in session.execute(cstmt).all()]
                    # Pick text-like columns
                    text_cols: List[str] = []
                    for c in cols:
                        dt = (c.data_type or "").lower()
                        if any(x in dt for x in ("char", "text", "name", "varchar")):
                            # If name-related question, prefer name-like columns first
                            if name_like_question and c.name and c.name.lower() in preferred_name_cols:
                                text_cols.insert(0, c.name)
                            else:
                                text_cols.append(c.name)
                        if len(text_cols) >= max_cols_per_table:
                            break
                    if not text_cols:
                        continue
                    # Build OR of tokens across selected columns
                    where_parts = []
                    params = {}
                    for i, tok in enumerate(tokens[:3]):  # cap tokens to 3
                        p = f"tok{i}"
                        params[p] = f"%{tok}%"
                        for col in text_cols:
                            where_parts.append(f"LOWER({col}) LIKE :{p}")
                    where_sql = " OR ".join(where_parts)
                    tbl = f"{t.schema}.{t.name}" if t.schema else t.name
                    sql = f"SELECT * FROM {tbl} WHERE ({where_sql}) LIMIT :limit"
                    params["limit"] = row_limit
                    try:
                        with engine.connect() as con:
                            rows = [dict(r._mapping) for r in con.execute(sql_text(sql), params).fetchall()]
                        if rows:
                            answers.append({
                                "server": s.name,
                                "table": t.name,
                                "schema": t.schema,
                                "rows": rows,
                                "rowcount": len(rows),
                            })
                            # Stop after first hit for now
                            break
                    except Exception as qe:
                        errors.append(f"{s.name}.{tbl}: {qe}")
                if answers:
                    break
            finally:
                try:
                    engine.dispose()
                except Exception:
                    pass

        if not answers:
            return None

        first = answers[0]
        answer_text = f"MCP fallback: {first['rowcount']} rækker fra {first.get('schema') + '.' if first.get('schema') else ''}{first['table']} på {first['server']}."
        return {
            "answered": True,
            "intent": "mcp_fallback",
            "question": question,
            "answers": answers,
            "answer_text": answer_text,
            "searched_servers": searched,
            "errors": errors,
        }
