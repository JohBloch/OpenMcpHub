"""
SQLModel database configuration with async support.
Modern database setup with connection pooling and monitoring.
"""

import logging
from contextlib import asynccontextmanager, contextmanager
from typing import AsyncGenerator, Generator

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine, event
from sqlalchemy.pool import QueuePool
from sqlmodel import SQLModel, Session

from .config import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Modern database manager with both sync and async support.
    Optimized for Azure deployment with proper connection handling.
    """
    
    def __init__(self):
        # Sync engine for compatibility
        self.sync_engine = None
        self.SessionLocal = None
        
        # Async engine for better performance
        self.async_engine = None
        self.AsyncSessionLocal = None
        
        self._initialize_engines()
    
    def _initialize_engines(self):
        """Initialize both sync and async database engines."""
        try:
            # Common engine configuration
            engine_config = {
                'poolclass': QueuePool,
                'pool_size': settings.database_pool_size,
                'pool_timeout': settings.database_pool_timeout,
                'pool_recycle': settings.database_pool_recycle,
                'pool_pre_ping': True,
                'echo': settings.debug,
            }
            
            # Sync engine
            sync_url = settings.database_url
            if sync_url.startswith('mysql+pymysql://'):
                sync_url = sync_url.replace('mysql+pymysql://', 'mysql+pymysql://')
            
            self.sync_engine = create_engine(sync_url, **engine_config)
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.sync_engine
            )
            
            # Async engine
            async_url = settings.database_url
            if async_url.startswith('mysql+pymysql://'):
                async_url = async_url.replace('mysql+pymysql://', 'mysql+aiomysql://')
            
            self.async_engine = create_async_engine(async_url, **engine_config)
            self.AsyncSessionLocal = async_sessionmaker(
                bind=self.async_engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # Setup event listeners
            self._setup_event_listeners()
            
            logger.info("Database engines initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    def _setup_event_listeners(self):
        """Setup SQLAlchemy event listeners for monitoring."""
        
        @event.listens_for(self.sync_engine, "connect")
        def set_connection_settings(dbapi_connection, connection_record):
            """Configure connection settings on connect."""
            logger.debug("New sync database connection established")
        
        if self.async_engine:
            @event.listens_for(self.async_engine.sync_engine, "connect")
            def set_async_connection_settings(dbapi_connection, connection_record):
                """Configure async connection settings on connect."""
                logger.debug("New async database connection established")
    
    async def create_tables(self):
        """Create all database tables using async engine."""
        try:
            async with self.async_engine.begin() as conn:
                # Import all models to ensure they're registered
                from ..models.sqlmodel_models import (
                    McpServer, McpConnection, McpServerLog, Configuration
                )
                
                await conn.run_sync(SQLModel.metadata.create_all)
                logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise
    
    def create_tables_sync(self):
        """Create all database tables using sync engine."""
        try:
            # Import all models to ensure they're registered
            from ..models.sqlmodel_models import (
                McpServer, McpConnection, McpServerLog, Configuration
            )
            
            SQLModel.metadata.create_all(bind=self.sync_engine)
            logger.info("Database tables created successfully (sync)")
        except Exception as e:
            logger.error(f"Failed to create database tables (sync): {e}")
            raise
    
    def get_session(self) -> Session:
        """Get a new sync database session."""
        if not self.SessionLocal:
            raise RuntimeError("Sync database not initialized")
        return self.SessionLocal()
    
    async def get_async_session(self) -> AsyncSession:
        """Get a new async database session."""
        if not self.AsyncSessionLocal:
            raise RuntimeError("Async database not initialized")
        return self.AsyncSessionLocal()
    
    def health_check(self) -> bool:
        """Perform sync database health check."""
        try:
            with self.get_session() as session:
                from sqlmodel import text
                session.exec(text("SELECT 1"))
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    async def async_health_check(self) -> bool:
        """Perform async database health check."""
        try:
            async with self.get_async_session() as session:
                from sqlmodel import text
                await session.exec(text("SELECT 1"))
                return True
        except Exception as e:
            logger.error(f"Async database health check failed: {e}")
            return False
    
    def get_pool_status(self) -> dict:
        """Get connection pool status for monitoring."""
        status = {}
        
        if self.sync_engine:
            pool = self.sync_engine.pool
            status['sync'] = {
                'pool_size': pool.size(),
                'checked_in': pool.checkedin(),
                'checked_out': pool.checkedout(),
                'overflow': pool.overflow(),
                'invalid': pool.invalid()
            }
        
        if self.async_engine:
            pool = self.async_engine.pool
            status['async'] = {
                'pool_size': pool.size(),
                'checked_in': pool.checkedin(),
                'checked_out': pool.checkedout(),
                'overflow': pool.overflow(),
                'invalid': pool.invalid()
            }
        
        return status


# Global database manager
db_manager = DatabaseManager()


# Dependency for FastAPI
def get_session() -> Generator[Session, None, None]:
    """
    FastAPI dependency for sync database sessions.
    Provides automatic session management with proper cleanup.
    """
    session = db_manager.get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for async database sessions.
    Provides automatic session management with proper cleanup.
    """
    async with db_manager.AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Context manager for sync database sessions.
    Backward compatibility with Flask version.
    """
    session = db_manager.get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@asynccontextmanager
async def get_async_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager for database sessions.
    For use in async contexts outside of FastAPI.
    """
    async with db_manager.AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def init_database():
    """Initialize database and create tables (sync version)."""
    try:
        db_manager.create_tables_sync()
        logger.info("Database initialization completed (sync)")
    except Exception as e:
        logger.error(f"Database initialization failed (sync): {e}")
        raise


async def init_database_async():
    """Initialize database and create tables (async version)."""
    try:
        await db_manager.create_tables()
        logger.info("Database initialization completed (async)")
    except Exception as e:
        logger.error(f"Database initialization failed (async): {e}")
        raise