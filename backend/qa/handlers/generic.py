import json
import os
import re
from typing import Any, Dict, Optional, Tuple

from sqlmodel import Session

from services.mcp_service import McpServerService
from services.qa_service import QaService
from .base import BaseHandler


def _load_config() -> Dict[str, Any]:
    base = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    cfg_path = os.path.join(base, 'config', 'nl_map.json')
    try:
        with open(cfg_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        # Minimal default
        return {
            "entities": {"person": {"synonyms": ["person"], "table_hints": ["user", "person", "contact"]}},
            "attributes": {"email": {"synonyms": ["email", "e-mail"], "columns": ["email"]}},
            "name_columns": ["full_name", "name", "first_name", "firstname", "last_name", "lastname"],
            "operators": {"length": {"synonyms": ["hvor langt", "length of"], "apply": "length"}},
        }


class GenericQaHandler(BaseHandler):
    cfg = _load_config()

    def can_handle(self, question: str) -> Optional[Dict[str, Any]]:
        q = (question or '').strip()
        if not q:
            return None
        # Extract operator (optional)
        operator = self._detect_operator(q)
        # Extract possessive name: Oles / Ole's
        name = self._extract_name(q)
        # Detect attribute via synonyms
        attr_key, attr_info = self._detect_attribute(q)
        if name:
            # Proceed even if attribute is unknown; we'll infer it from catalog in execute()
            return {"intent": "generic", "name": name, "attribute": attr_key, "operator": operator, "attr_info": attr_info, "question": q}
        return None

    def execute(self, ctx: Dict[str, Any], payload: Dict[str, Any], session: Session, svc: McpServerService) -> Dict[str, Any]:
        name: str = ctx.get("name")
        attribute: Optional[str] = ctx.get("attribute")
        operator: Optional[str] = ctx.get("operator")
        attr_info: Dict[str, Any] = ctx.get("attr_info") or {}

        server_name = (payload or {}).get("server_name")
        limit = int((payload or {}).get("limit") or 5)

        db_servers = QaService.list_database_servers(session, svc, server_name)
        # If attribute not provided, try to infer from question and catalog column names
        if not attribute:
            inferred_attr, inferred_info = self._infer_attribute_from_catalog(session, db_servers, ctx.get("question") or "")
            if inferred_attr:
                attribute = inferred_attr
                attr_info = inferred_info

        # Use QaService helper to locate emails when attribute is email, otherwise apply a generic scan
        if attribute == 'email':
            results, searched, errors = QaService.find_emails_for_name(session, db_servers, name, limit)
        else:
            results, searched, errors = self._generic_attribute_scan(session, db_servers, name, attribute, attr_info, limit)

        if not results:
            return {
                "answered": False,
                "question": ctx.get("question"),
                "name": name,
                "answers": [],
                "searched_servers": searched,
                "errors": errors,
                "reason": "No matches found",
            }

        top = results[0]
        # Render answer
        if operator == 'length' and attribute and top.get(attribute):
            val = str(top.get(attribute))
            answer_text = f"{name}'s {attribute} er {len(val)} tegn lang."
        else:
            # Generic: show attribute value if available, else dump first record fields
            if attribute and attribute in top and top.get(attribute) is not None:
                answer_text = f"{name}'s {attribute} er {top.get(attribute)} (fundet i {top.get('table')} på server {top.get('server')})."
            else:
                answer_text = f"Fundet post for {name} i {top.get('table')} på server {top.get('server')}"

        return {
            "answered": True,
            "question": ctx.get("question"),
            "name": name,
            "attribute": attribute,
            "answers": results,
            "answer_text": answer_text,
            "searched_servers": searched,
        }

    # --- helpers ---
    def _detect_operator(self, q: str) -> Optional[str]:
        ops = self.cfg.get('operators', {})
        for key, info in ops.items():
            for syn in info.get('synonyms', []):
                if re.search(rf"\b{re.escape(syn)}\b", q, flags=re.IGNORECASE):
                    return key
        return None

    def _extract_name(self, q: str) -> Optional[str]:
        # Danish possessive (Oles) or English (Ole's)
        m = re.search(r"([\wÆØÅæøå]+)(?:s|'s)\s+(?:e-?mail|mailadresse|telefon|telefonnummer|tlf|address|adresse|email|phone)\b", q, flags=re.IGNORECASE)
        if m:
            return m.group(1)
        # Simpler fallback: "for/til <name>" constructs
        m2 = re.search(r"(?:for|til)\s+([\wÆØÅæøå]+)\b", q, flags=re.IGNORECASE)
        if m2:
            return m2.group(1)
        return None

    def _detect_attribute(self, q: str) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        attrs = self.cfg.get('attributes', {})
        for key, info in attrs.items():
            for syn in info.get('synonyms', []):
                if re.search(rf"\b{re.escape(syn)}\b", q, flags=re.IGNORECASE):
                    return key, info
        return None, None

    def _infer_attribute_from_catalog(self, session: Session, db_servers, question: str) -> Tuple[Optional[str], Dict[str, Any]]:
        """Infer an attribute from the question by matching tokens to catalog column names across the selected servers.
        Returns (attribute_key, attr_info) where attr_info = { 'columns': [colname] }.
        """
        from sqlmodel import select
        from models.sqlmodel_models import CatalogSource, CatalogTable, CatalogColumn
        # Normalize tokens
        tokens = [t.lower() for t in re.findall(r"[\wÆØÅæøå]+", question)]
        # Prioritize common attributes if present
        preferred = [
            ("email", ["email", "e-mail", "mail", "mailadresse"]),
            ("phone", ["telefon", "telefonnummer", "tlf", "phone"]),
            ("address", ["adresse", "address"]),
        ]
        for key, syns in preferred:
            if any(s in tokens for s in [s.lower() for s in syns]):
                # Verify existence in catalog
                col = self._find_first_matching_column_in_catalog(session, db_servers, [key]) or \
                      self._find_first_matching_column_in_catalog(session, db_servers, syns)
                if col:
                    return key, {"columns": [col]}
        # Generic match: find any column name that appears in tokens
        all_syns = list({t for t in tokens if len(t) >= 3})  # ignore very short tokens
        col = self._find_first_matching_column_in_catalog(session, db_servers, all_syns)
        if col:
            # Use the column name as attribute key too
            return col, {"columns": [col]}
        return None, {}

    def _find_first_matching_column_in_catalog(self, session: Session, db_servers, candidates: list) -> Optional[str]:
        from sqlmodel import select
        from models.sqlmodel_models import CatalogSource, CatalogTable, CatalogColumn
        cands_lower = [c.lower() for c in candidates]
        for s in db_servers:
            cat_src = session.execute(select(CatalogSource).where(CatalogSource.server_id == s.id)).first()
            if not cat_src:
                continue
            tstmt = select(CatalogTable).where(CatalogTable.source_id == cat_src[0].id)
            tables = [r[0] for r in session.execute(tstmt).all()]
            for t in tables:
                cstmt = select(CatalogColumn).where(CatalogColumn.table_id == t.id)
                cols = [r[0] for r in session.execute(cstmt).all()]
                for c in cols:
                    if not c.name:
                        continue
                    n = c.name.lower()
                    # direct equal or contains
                    if n in cands_lower or any(n.find(tok) >= 0 for tok in cands_lower):
                        return c.name
        return None

    def _generic_attribute_scan(self, session: Session, db_servers, name: str, attribute: str, attr_info: Dict[str, Any], limit: int):
        from sqlalchemy import create_engine, text as sql_text
        from sqlalchemy import inspect as sa_inspect
        from sqlmodel import select
        from models.sqlmodel_models import CatalogSource, CatalogTable, CatalogColumn
        results = []
        errors = []
        searched = []
        name_like = f"%{name.lower()}%"
        name_cols = self.cfg.get('name_columns', [])
        attr_cols = attr_info.get('columns', [])
        table_hints = []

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

                # Prefer catalog candidates first
                candidates = []
                cat_stmt = select(CatalogSource).where(CatalogSource.server_id == s.id)
                cat_src = session.execute(cat_stmt).first()
                if cat_src:
                    tstmt = select(CatalogTable).where(CatalogTable.source_id == cat_src[0].id)
                    tables = [r[0] for r in session.execute(tstmt).all()]
                    for t in tables:
                        cstmt = select(CatalogColumn).where(CatalogColumn.table_id == t.id)
                        cols = [r[0] for r in session.execute(cstmt).all()]
                        col_names = [c.name for c in cols if c.name]
                        if not col_names:
                            continue
                        has_name_cols = [c for c in col_names if c.lower() in [x.lower() for x in name_cols]]
                        has_attr_cols = [c for c in col_names if c.lower() in [x.lower() for x in attr_cols]]
                        if has_name_cols and has_attr_cols:
                            candidates.append({
                                "table": t.name,
                                "schema": t.schema,
                                "attr_col": has_attr_cols[0],
                                "name_cols": has_name_cols,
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
                        t for t in tables if any(h in t.lower() for h in table_hints)
                    ] or tables
                    for t in preferred_tables:
                        try:
                            cols = insp.get_columns(t)
                        except Exception:
                            cols = []
                        col_names = [c.get("name") for c in cols]
                        if not col_names:
                            continue
                        has_name_cols = [c for c in col_names if c and c.lower() in [x.lower() for x in name_cols]]
                        has_attr_cols = [c for c in col_names if c and c.lower() in [x.lower() for x in attr_cols]]
                        if has_name_cols and has_attr_cols:
                            candidates.append({
                                "table": t,
                                "schema": None,
                                "attr_col": has_attr_cols[0],
                                "name_cols": has_name_cols,
                            })

                # Execute queries for candidates
                for cnd in candidates:
                    tbl = f"{cnd['schema']}.{cnd['table']}" if cnd.get("schema") else cnd["table"]
                    attr_col = cnd["attr_col"]
                    where_parts = [f"LOWER({c}) LIKE :name_like" for c in cnd["name_cols"]]
                    where_sql = " OR ".join(where_parts)
                    sql = f"SELECT {', '.join(cnd['name_cols'] + [attr_col])} FROM {tbl} WHERE ({where_sql}) AND {attr_col} IS NOT NULL LIMIT :limit"
                    with engine.connect() as con:
                        rows = con.execute(sql_text(sql), {"name_like": name_like, "limit": limit}).fetchall()
                        for r in rows:
                            rec = dict(r._mapping)
                            out = {
                                "server": s.name,
                                "table": cnd["table"],
                                attribute: rec.get(attr_col),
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
