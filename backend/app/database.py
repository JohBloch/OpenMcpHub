"""
Database configuration and session management.
Implements Azure best practices for database connectivity with connection pooling and monitoring.
"""

import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import DisconnectionError, TimeoutError as SQLTimeoutError

from .config import settings
from sqlmodel import SQLModel, create_engine
from ..models.sqlmodel_models import *  # noqa: F401,F403 ensure models registered

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Database manager with connection pooling and health monitoring.
    Implements Azure best practices for reliable database connectivity.
    """
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize database engine with optimized configuration."""
        try:
            # Database connection configuration optimized for Azure
            engine_config = {
                'poolclass': QueuePool,
                'pool_size': settings.database_pool_size,
                'pool_timeout': settings.database_pool_timeout,
                'pool_recycle': settings.database_pool_recycle,
                'pool_pre_ping': True,  # Validates connections before use
                'echo': settings.debug,  # SQL logging in debug mode
                'connect_args': {
                    'charset': 'utf8mb4',
                    'connect_timeout': 30,
                    'read_timeout': 30,
                    'write_timeout': 30,
                    'autocommit': False,
                    'ssl_disabled': not settings.database_url.startswith('mysql+pymysql://') or 'ssl' in settings.database_url,
                    'sql_mode': 'TRADITIONAL,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO'
                }
            }
            
            # Create engine
            self.engine = create_engine(settings.database_url, **engine_config)
            
            # Setup event listeners for monitoring
            self._setup_event_listeners()
            
            # Create session factory
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logger.info("Database engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    def _setup_event_listeners(self):
        """Setup SQLAlchemy event listeners for monitoring and debugging."""
        
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            """Configure connection settings on connect."""
            logger.debug("New database connection established")
        
        @event.listens_for(self.engine, "checkout")
        def receive_checkout(dbapi_connection, connection_record, connection_proxy):
            """Monitor connection checkout from pool."""
            logger.debug("Connection checked out from pool")
        
        @event.listens_for(self.engine, "checkin")
        def receive_checkin(dbapi_connection, connection_record):
            """Monitor connection checkin to pool."""
            logger.debug("Connection checked in to pool")
        
        @event.listens_for(self.engine, "invalidate")
        def receive_invalidate(dbapi_connection, connection_record, exception):
            """Handle connection invalidation."""
            logger.warning(f"Database connection invalidated: {exception}")
    
    def create_tables(self):
        try:
            model_names = list(SQLModel.metadata.tables.keys())
            if not model_names:
                logger.warning("No models registered in SQLModel.metadata before create_all()")
            else:
                logger.info(f"Preparing to create tables: {model_names}")
            SQLModel.metadata.create_all(bind=self.engine)
            created = []
            try:
                with self.engine.connect() as conn:
                    result = conn.execute("SHOW TABLES")
                    created = [r[0] for r in result]
            except Exception:
                pass
            logger.info(f"Database tables created/verified: {created}")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise
    
    def get_session(self) -> Session:
        """Get a new database session."""
        if not self.SessionLocal:
            raise RuntimeError("Database not initialized")
        return self.SessionLocal()
    
    def health_check(self) -> bool:
        """Perform database health check."""
        try:
            with self.get_session() as session:
                session.execute("SELECT 1")
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    def get_pool_status(self) -> dict:
        """Get connection pool status for monitoring."""
        if not self.engine:
            return {}
        
        pool = self.engine.pool
        return {
            'pool_size': pool.size(),
            'checked_in': pool.checkedin(),
            'checked_out': pool.checkedout(),
            'overflow': pool.overflow(),
            'invalid': pool.invalid()
        }


# Global database manager instance
db_manager = DatabaseManager()


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Context manager for database sessions with automatic cleanup.
    Implements proper error handling and resource management.
    """
    session = db_manager.get_session()
    try:
        yield session
        session.commit()
    except DisconnectionError as e:
        logger.error(f"Database disconnection error: {e}")
        session.rollback()
        # Invalidate the connection to force reconnection
        session.connection().invalidate()
        raise
    except SQLTimeoutError as e:
        logger.error(f"Database timeout error: {e}")
        session.rollback()
        raise
    except Exception as e:
        logger.error(f"Database session error: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def init_database():
    """Initialize database and create tables."""
    try:
        logger.info(f"Initializing database with URL: {settings.database_url}")
        db_manager.create_tables()
        logger.info("Database initialization completed")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise