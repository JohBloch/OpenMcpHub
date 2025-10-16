"""Lightweight database manager for FastAPI runtime (decoupled from Flask app package)."""
import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import DisconnectionError, TimeoutError as SQLTimeoutError
from sqlmodel import SQLModel, create_engine, Session

from fastapi_settings import settings  # minimal settings
from models import sqlmodel_models  # noqa: F401 ensure models imported

logger = logging.getLogger(__name__)


class DatabaseManager:
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._initialize_database()

    def _initialize_database(self):
        try:
            url = make_url(settings.database_url)
            if url.get_backend_name() == "sqlite":
                # Lightweight config for SQLite (used in tests)
                engine_config = {
                    'echo': settings.debug,
                    'connect_args': {
                        'check_same_thread': False,
                    }
                }
            else:
                engine_config = {
                    'poolclass': QueuePool,
                    'pool_size': 10,
                    'pool_timeout': 30,
                    'pool_recycle': 3600,
                    'pool_pre_ping': True,
                    'echo': settings.debug,
                    'connect_args': {
                        'charset': 'utf8mb4',
                        'connect_timeout': 30,
                        'read_timeout': 30,
                        'write_timeout': 30,
                        'autocommit': False,
                    }
                }
            self.engine = create_engine(settings.database_url, **engine_config)
            self._setup_event_listeners()
            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine, class_=Session)
            logger.info("Database engine initialized (fastapi)")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise

    def _setup_event_listeners(self):
        @event.listens_for(self.engine, "connect")
        def _connect(dbapi_connection, connection_record):
            logger.debug("DB connect")

    def create_tables(self):
        try:
            SQLModel.metadata.create_all(bind=self.engine)
            from sqlalchemy import text
            with self.engine.connect() as conn:
                try:
                    result = conn.execute(text("SHOW TABLES"))  # type: ignore
                    tables = [r[0] for r in result]
                except Exception:
                    tables = []
            logger.info(f"Tables present: {tables}")
        except Exception as e:
            logger.error(f"Failed to create tables: {e}")
            raise

    def get_session(self) -> Session:
        if not self.SessionLocal:
            raise RuntimeError("DB not initialized")
        return self.SessionLocal()


db_manager = DatabaseManager()


def init_database():
    logger.info("Initializing DB schema (fastapi)")
    db_manager.create_tables()


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    session = db_manager.get_session()
    try:
        yield session
        session.commit()
    except (DisconnectionError, SQLTimeoutError) as e:
        session.rollback()
        logger.error(f"DB session error: {e}")
        raise
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
