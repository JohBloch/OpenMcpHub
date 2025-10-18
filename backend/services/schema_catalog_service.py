from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timezone

from sqlmodel import Session, select
from sqlalchemy import create_engine
from sqlalchemy import inspect as sa_inspect

from models.sqlmodel_models import CatalogSource, CatalogTable, CatalogColumn, McpServer


class SchemaCatalogService:
    """Service to introspect external database schemas and persist them into the admin DB."""

    def __init__(self, session: Session):
        self.session = session

    def _extract_connection_string(self, cfg: Dict[str, Any]) -> Optional[str]:
        keys = [
            "connection_string",
            "postgres_connection_string",
            "POSTGRES_CONNECTION_STRING",
            "mssql_connection_string",
            "MSSQL_CONNECTION_STRING",
            "oracle_connection_string",
            "ORACLE_CONNECTION_STRING",
            "sqlite_connection_string",
        ]
        for k in keys:
            if cfg.get(k):
                return str(cfg.get(k))
        return None

    def _resolve_db_type(self, url: str) -> str:
        try:
            from sqlalchemy.engine import make_url
            return make_url(url).get_backend_name() or "unknown"
        except Exception:
            return "unknown"

    def _delete_existing_source(self, server_id: int) -> None:
        # Delete existing catalog entries for this server (cascade will remove tables/columns)
        stmt = select(CatalogSource).where(CatalogSource.server_id == server_id)
        rows = [r[0] for r in self.session.execute(stmt).all()]
        for src in rows:
            self.session.delete(src)
        self.session.commit()

    def refresh(self, server_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Refresh the schema catalog for one or all database servers.
        Returns summary counts.
        """
        # Find database servers
        stmt = select(McpServer)
        if server_name:
            stmt = stmt.where(McpServer.name == server_name)
        servers: List[McpServer] = [r[0] for r in self.session.execute(stmt).all()]
        # Filter on server_type == 'database' (handle Enum-backed values)
        def _server_type_value(val: Any) -> str:
            try:
                # If Enum (e.g., McpServerType), prefer .value; else cast to str
                v = getattr(val, "value", val)
                return str(v).lower().strip()
            except Exception:
                return str(val).lower().strip()

        servers = [s for s in servers if _server_type_value(getattr(s, "server_type", "")) == "database"]

        total_sources = 0
        total_tables = 0
        total_columns = 0
        errors: List[str] = []

        for s in servers:
            cfg = s.configuration or {}
            conn_str = self._extract_connection_string(cfg)
            if not conn_str:
                errors.append(f"{s.name}: missing connection string")
                continue

            # Clear existing source for this server
            self._delete_existing_source(s.id)

            engine = None
            try:
                engine = create_engine(conn_str, pool_pre_ping=True, future=True)
                db_type = self._resolve_db_type(conn_str)

                source = CatalogSource(
                    server_id=s.id,
                    server_name=s.name,
                    db_type=db_type,
                    refreshed_at=datetime.now(timezone.utc),
                )
                self.session.add(source)
                self.session.commit()
                self.session.refresh(source)

                mode = str((cfg.get("catalog_refresh_mode") or "direct")).lower().strip()
                # 'mcp' mode: use SQL queries (simulating MCP's own schema view); else: SQLAlchemy inspector
                if mode == "mcp":
                    t_count, c_count = self._introspect_via_sql(engine, db_type, source)
                    total_tables += t_count
                    total_columns += c_count
                else:
                    insp = sa_inspect(engine)
                    # Enumerate schemas and tables
                    try:
                        schema_names = insp.get_schema_names()
                    except Exception:
                        schema_names = [None]

                    for schm in schema_names:
                        try:
                            table_names = insp.get_table_names(schema=schm)  # excludes views by default
                        except Exception:
                            table_names = []

                        for tname in table_names:
                            table = CatalogTable(
                                source_id=source.id,
                                name=tname,
                                schema=schm,
                                table_type="table",
                                row_count=None,
                            )
                            self.session.add(table)
                            self.session.commit()
                            self.session.refresh(table)
                            total_tables += 1

                            # Columns
                            try:
                                cols = insp.get_columns(tname, schema=schm)
                            except Exception:
                                cols = []
                            for c in cols:
                                try:
                                    dt = None
                                    try:
                                        dt = str(c.get("type")) if c.get("type") is not None else None
                                    except Exception:
                                        dt = None
                                    col = CatalogColumn(
                                        table_id=table.id,
                                        name=c.get("name"),
                                        data_type=dt,
                                        is_nullable=bool(c.get("nullable", True)),
                                        default=str(c.get("default")) if c.get("default") is not None else None,
                                        length=getattr(c.get("type"), "length", None) if c.get("type") is not None else None,
                                        numeric_precision=getattr(c.get("type"), "precision", None) if c.get("type") is not None else None,
                                        numeric_scale=getattr(c.get("type"), "scale", None) if c.get("type") is not None else None,
                                    )
                                    self.session.add(col)
                                    total_columns += 1
                                except Exception:
                                    continue
                            self.session.commit()

                total_sources += 1
            except Exception as e:
                errors.append(f"{s.name}: {e}")
            finally:
                try:
                    if engine:
                        engine.dispose()
                except Exception:
                    pass

        return {
            "refreshed": total_sources,
            "tables": total_tables,
            "columns": total_columns,
            "errors": errors,
        }

    def list_catalog(self, server_name: Optional[str] = None) -> Dict[str, Any]:
        """Return catalog data with optional filter by server name."""
        out: Dict[str, Any] = {"sources": []}
        stmt = select(CatalogSource)
        if server_name:
            stmt = stmt.where(CatalogSource.server_name == server_name)
        sources: List[CatalogSource] = [r[0] for r in self.session.execute(stmt).all()]

        for src in sources:
            # Eager-load tables and columns
            tstmt = select(CatalogTable).where(CatalogTable.source_id == src.id)
            tables: List[CatalogTable] = [r[0] for r in self.session.execute(tstmt).all()]
            src_entry = {
                "server_name": src.server_name,
                "db_type": src.db_type,
                "refreshed_at": src.refreshed_at.isoformat() if src.refreshed_at else None,
                "tables": [],
            }
            for t in tables:
                cstmt = select(CatalogColumn).where(CatalogColumn.table_id == t.id)
                cols: List[CatalogColumn] = [r[0] for r in self.session.execute(cstmt).all()]
                src_entry["tables"].append({
                    "schema": t.schema,
                    "name": t.name,
                    "table_type": t.table_type,
                    "row_count": t.row_count,
                    "columns": [
                        {
                            "name": c.name,
                            "data_type": c.data_type,
                            "is_nullable": c.is_nullable,
                            "default": c.default,
                            "length": c.length,
                            "numeric_precision": c.numeric_precision,
                            "numeric_scale": c.numeric_scale,
                        }
                        for c in cols
                    ],
                })
            out["sources"].append(src_entry)

        return out

    # --- helpers: SQL-based introspection (MCP-like) ---
    def _introspect_via_sql(self, engine, db_type: str, source: CatalogSource) -> Tuple[int, int]:
        """Use read-only SQL to collect schemas, tables, and columns. Currently supports PostgreSQL.
        Returns (tables_count, columns_count).
        """
        from sqlalchemy import text as sql_text
        total_tables = 0
        total_columns = 0
        try:
            if db_type.startswith("postgres") or db_type.startswith("postgresql"):
                with engine.connect() as con:
                    # Get non-system schemas
                    schemas = [r[0] for r in con.execute(sql_text(
                        """
                        SELECT nspname
                        FROM pg_namespace
                        WHERE nspname NOT IN ('pg_catalog','information_schema')
                          AND nspname NOT LIKE 'pg_toast%'
                        ORDER BY nspname
                        """
                    ))]
                    if not schemas:
                        schemas = ["public"]

                    for schm in schemas:
                        # Base tables only
                        tables = [r[0] for r in con.execute(sql_text(
                            """
                            SELECT tablename
                            FROM pg_catalog.pg_tables
                            WHERE schemaname = :schema
                            ORDER BY tablename
                            """
                        ), {"schema": schm})]

                        for tname in tables:
                            table = CatalogTable(
                                source_id=source.id,
                                name=tname,
                                schema=schm,
                                table_type="table",
                                row_count=None,
                            )
                            self.session.add(table)
                            self.session.commit()
                            self.session.refresh(table)
                            total_tables += 1

                            # Columns for table
                            cols = con.execute(sql_text(
                                """
                                SELECT c.column_name,
                                       c.is_nullable,
                                       c.data_type,
                                       c.character_maximum_length,
                                       c.numeric_precision,
                                       c.numeric_scale,
                                       c.column_default
                                FROM information_schema.columns c
                                WHERE c.table_schema = :schema AND c.table_name = :table
                                ORDER BY c.ordinal_position
                                """
                            ), {"schema": schm, "table": tname}).mappings().all()

                            for c in cols:
                                col = CatalogColumn(
                                    table_id=table.id,
                                    name=c.get("column_name"),
                                    data_type=c.get("data_type"),
                                    is_nullable=(str(c.get("is_nullable")).upper() == "YES"),
                                    default=str(c.get("column_default")) if c.get("column_default") is not None else None,
                                    length=c.get("character_maximum_length"),
                                    numeric_precision=c.get("numeric_precision"),
                                    numeric_scale=c.get("numeric_scale"),
                                )
                                self.session.add(col)
                                total_columns += 1
                            self.session.commit()
            else:
                # Fallback to no-op; caller will use inspector path when mode != 'mcp'
                pass
        except Exception:
            # Any error here will be surfaced by caller as part of refresh error handling
            raise
        return total_tables, total_columns
