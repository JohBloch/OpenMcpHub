"""
MCP Server service layer.
Handles MCP server lifecycle, connections, and operations with proper error handling and monitoring.
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum

import httpx
import websockets
from sqlmodel import Session, select
from prometheus_client import Counter, Histogram, Gauge

from models.sqlmodel_models import (
    McpServer,
    McpConnection,
    McpServerLog,
    McpServerType,
    McpServerStatus,
)
from fastapi_settings import settings

logger = logging.getLogger(__name__)

# Prometheus metrics
mcp_requests_total = Counter('mcp_requests_total', 'Total MCP requests', ['server_name', 'operation', 'status'])
mcp_request_duration = Histogram('mcp_request_duration_seconds', 'MCP request duration', ['server_name', 'operation'])
mcp_active_connections = Gauge('mcp_active_connections', 'Active MCP connections', ['server_name'])


class McpProtocolError(Exception):
    """Custom exception for MCP protocol errors."""
    pass


class McpConnectionError(Exception):
    """Custom exception for MCP connection errors."""
    pass


class McpServerService:
    """
    Service for managing MCP servers with Azure best practices.
    Implements connection pooling, retry logic, and comprehensive monitoring.
    """
    
    def __init__(self, db_session: Session):
        self.db_session = db_session
        self._active_connections: Dict[str, Any] = {}
        self._connection_pools: Dict[int, List[Any]] = {}
    
    async def register_server(self, server_config: Dict[str, Any]) -> McpServer:
        """
        Register a new MCP server with validation and security checks.
        
        Args:
            server_config: Configuration dictionary for the MCP server
            
        Returns:
            McpServer: Created server instance
            
        Raises:
            ValueError: If configuration is invalid
            McpProtocolError: If server validation fails
        """
        try:
            # Validate configuration
            self._validate_server_config(server_config)
            
            # Create server instance
            server = McpServer(
                name=server_config['name'],
                description=server_config.get('description'),
                server_type=server_config['server_type'],
                configuration=server_config.get('configuration', {}),
                endpoint_url=server_config.get('endpoint_url'),
                port=server_config.get('port'),
                use_ssl=server_config.get('use_ssl', True),
                auth_type=server_config.get('auth_type'),
                timeout_seconds=server_config.get('timeout_seconds', settings.mcp_server_timeout),
                max_connections=server_config.get('max_connections', settings.mcp_max_concurrent_connections),
                retry_attempts=server_config.get('retry_attempts', 3),
                health_check_interval=server_config.get('health_check_interval', 60),
                created_by=server_config.get('created_by'),
                status=McpServerStatus.CONFIGURING.value
            )
            
            # Save to database
            self.db_session.add(server)
            self.db_session.commit()
            
            # Log registration
            await self._log_server_event(
                server.id, 
                'INFO', 
                f"MCP server '{server.name}' registered successfully",
                {'operation': 'register_server', 'server_type': server.server_type}
            )
            
            # Initialize connection pool
            self._connection_pools[server.id] = []
            
            # Perform initial health check
            health_status = await self._health_check(server)
            if health_status:
                server.status = McpServerStatus.ACTIVE.value
            else:
                server.status = McpServerStatus.ERROR.value
            
            self.db_session.commit()
            
            return server
            
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Failed to register MCP server: {e}")
            raise McpProtocolError(f"Server registration failed: {str(e)}")
    
    def _validate_server_config(self, config: Dict[str, Any]) -> None:
        """Validate MCP server configuration."""
        required_fields = ['name', 'server_type']
        
        for field in required_fields:
            if field not in config:
                raise ValueError(f"Missing required field: {field}")
        
        # Normalize and validate server type
        st = config['server_type']
        if isinstance(st, str):
            st_norm = st.lower()
        else:
            st_norm = str(st)
        config['server_type'] = st_norm
        if st_norm not in [t.value for t in McpServerType]:
            raise ValueError(f"Invalid server type: {config['server_type']}")
        
        # Type-specific validation
        server_type = config['server_type']
        
        if server_type == McpServerType.FILE.value:
            self._validate_file_server_config(config)
        elif server_type == McpServerType.DATABASE.value:
            self._validate_database_server_config(config)
        elif server_type == McpServerType.KAFKA.value:
            self._validate_kafka_server_config(config)
        elif server_type == McpServerType.CONFLUENCE.value:
            self._validate_confluence_server_config(config)
        elif server_type == McpServerType.API.value:
            self._validate_api_server_config(config)
    
    def _validate_file_server_config(self, config: Dict[str, Any]) -> None:
        """Validate file MCP server configuration."""
        file_config = config.get('configuration', {})
        
        if 'base_path' not in file_config:
            raise ValueError("File server requires 'base_path' in configuration")
        
        # Validate allowed extensions if specified
        if 'allowed_extensions' in file_config:
            if not isinstance(file_config['allowed_extensions'], list):
                raise ValueError("'allowed_extensions' must be a list")
    
    def _validate_database_server_config(self, config: Dict[str, Any]) -> None:
        """Validate database MCP server configuration."""
        db_config = config.get('configuration', {})
        required_db_fields = ['host', 'database', 'username']
        
        for field in required_db_fields:
            if field not in db_config:
                raise ValueError(f"Database server requires '{field}' in configuration")
    
    def _validate_kafka_server_config(self, config: Dict[str, Any]) -> None:
        """Validate Kafka MCP server configuration."""
        kafka_config = config.get('configuration', {})
        
        if 'bootstrap_servers' not in kafka_config:
            raise ValueError("Kafka server requires 'bootstrap_servers' in configuration")
    
    def _validate_confluence_server_config(self, config: Dict[str, Any]) -> None:
        """Validate Confluence MCP server configuration."""
        confluence_config = config.get('configuration', {})
        required_confluence_fields = ['base_url', 'username']
        
        for field in required_confluence_fields:
            if field not in confluence_config:
                raise ValueError(f"Confluence server requires '{field}' in configuration")

    def _validate_api_server_config(self, config: Dict[str, Any]) -> None:
        """Validate generic API MCP server configuration."""
        # For API servers we require an endpoint_url to probe
        if not config.get('endpoint_url'):
            raise ValueError("API server requires 'endpoint_url' to be set")
    
    async def _health_check(self, server: McpServer) -> bool:
        """
        Perform health check on MCP server with retry logic.
        
        Args:
            server: MCP server to check
            
        Returns:
            bool: True if server is healthy, False otherwise
        """
        max_retries = server.retry_attempts
        
        for attempt in range(max_retries):
            try:
                start_time = datetime.now(timezone.utc)
                
                # Server type specific health checks
                if server.server_type == McpServerType.FILE.value:
                    healthy = await self._check_file_server_health(server)
                elif server.server_type == McpServerType.DATABASE.value:
                    healthy = await self._check_database_server_health(server)
                elif server.server_type == McpServerType.KAFKA.value:
                    healthy = await self._check_kafka_server_health(server)
                elif server.server_type == McpServerType.CONFLUENCE.value:
                    healthy = await self._check_confluence_server_health(server)
                elif server.server_type == McpServerType.API.value:
                    healthy = await self._check_api_server_health(server)
                elif server.server_type == McpServerType.CUSTOM.value:
                    # Allow custom servers to opt-out of health checks via configuration
                    cfg = server.configuration or {}
                    # Default to skipping health check to avoid false negatives for stdio/proc-based MCP servers
                    if cfg.get('skip_health_check', True):
                        healthy = True
                    else:
                        healthy = False
                else:
                    healthy = False
                
                duration = (datetime.now(timezone.utc) - start_time).total_seconds()
                
                # Record metrics
                status = 'success' if healthy else 'failure'
                mcp_requests_total.labels(
                    server_name=server.name, 
                    operation='health_check', 
                    status=status
                ).inc()
                mcp_request_duration.labels(
                    server_name=server.name, 
                    operation='health_check'
                ).observe(duration)
                
                if healthy:
                    await self._log_server_event(
                        server.id, 
                        'INFO', 
                        f"Health check passed for server '{server.name}'",
                        {'operation': 'health_check', 'duration_ms': int(duration * 1000)}
                    )
                    return True
                
            except Exception as e:
                logger.warning(f"Health check attempt {attempt + 1} failed for server {server.name}: {e}")
                
                await self._log_server_event(
                    server.id, 
                    'WARNING', 
                    f"Health check attempt {attempt + 1} failed",
                    {
                        'operation': 'health_check', 
                        'attempt': attempt + 1,
                        'error': str(e)
                    }
                )
                
                if attempt < max_retries - 1:
                    # Exponential backoff
                    wait_time = 2 ** attempt
                    await asyncio.sleep(wait_time)
        
        await self._log_server_event(
            server.id, 
            'ERROR', 
            f"Health check failed for server '{server.name}' after {max_retries} attempts",
            {'operation': 'health_check', 'max_retries': max_retries}
        )
        
        return False
    
    async def _check_file_server_health(self, server: McpServer) -> bool:
        """Check health of file MCP server."""
        try:
            # For file servers, check if base path is accessible
            import os
            base_path = server.configuration.get('base_path')
            if base_path and os.path.exists(base_path) and os.path.isdir(base_path):
                return True
            return False
        except Exception:
            return False
    
    async def _check_database_server_health(self, server: McpServer) -> bool:
        """Check health of database MCP server."""
        try:
            # Implement database connection test
            # This would involve connecting to the configured database
            # For now, return True as placeholder
            return True
        except Exception:
            return False
    
    async def _check_kafka_server_health(self, server: McpServer) -> bool:
        """Check health of Kafka MCP server."""
        try:
            from confluent_kafka import Consumer
            
            config = server.configuration
            consumer_config = {
                'bootstrap.servers': config.get('bootstrap_servers', settings.kafka_bootstrap_servers),
                'group.id': f'mcphub-health-{uuid.uuid4()}',
                'auto.offset.reset': 'earliest',
                'enable.auto.commit': False
            }
            
            # Add security configuration if needed
            if config.get('security_protocol'):
                consumer_config['security.protocol'] = config['security_protocol']
            
            consumer = Consumer(consumer_config)
            
            # Get cluster metadata to test connection
            metadata = consumer.list_topics(timeout=server.timeout_seconds)
            consumer.close()
            
            return len(metadata.topics) >= 0
            
        except Exception as e:
            logger.debug(f"Kafka health check failed: {e}")
            return False
    
    async def _check_confluence_server_health(self, server: McpServer) -> bool:
        """Check health of Confluence MCP server."""
        try:
            config = server.configuration
            base_url = config.get('base_url')
            
            if not base_url:
                return False
            
            async with httpx.AsyncClient(timeout=server.timeout_seconds) as client:
                # Try to access Confluence API status endpoint
                response = await client.get(f"{base_url}/rest/api/status")
                return response.status_code == 200
                
        except Exception as e:
            logger.debug(f"Confluence health check failed: {e}")
            return False

    async def _check_api_server_health(self, server: McpServer) -> bool:
        """Check health of a generic HTTP API MCP server.

        Probes either endpoint_url directly or endpoint_url + health_path from configuration.
        Supports optional Bearer token via configuration token or environment variable name.
        """
        try:
            import os
            base = server.endpoint_url
            if not base:
                return False

            cfg = server.configuration or {}
            health_path = cfg.get('health_path', '')  # e.g. '/health' or '/api/health'
            url = f"{base.rstrip('/')}{health_path}" if health_path else base

            headers = {}
            if server.auth_type == 'bearer':
                token = cfg.get('token')
                if not token and cfg.get('token_env'):
                    token = os.getenv(str(cfg.get('token_env')))
                if token:
                    headers['Authorization'] = f"Bearer {token}"

            async with httpx.AsyncClient(timeout=server.timeout_seconds, verify=server.use_ssl) as client:
                resp = await client.get(url, headers=headers)
                return 200 <= resp.status_code < 400
        except Exception as e:
            logger.debug(f"API health check failed for {server.name}: {e}")
            return False
    
    async def _log_server_event(
        self, 
        server_id: int, 
        level: str, 
        message: str, 
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log server event to database."""
        try:
            log_entry = McpServerLog(
                server_id=server_id,
                level=level,
                message=message,
                details=json.dumps(details) if details else None,
                request_id=details.get('request_id') if details else None,
                operation=details.get('operation') if details else None,
                duration_ms=details.get('duration_ms') if details else None,
                source='McpServerService'
            )
            
            self.db_session.add(log_entry)
            self.db_session.commit()
            
        except Exception as e:
            logger.error(f"Failed to log server event: {e}")
    
    def get_servers(self, status: Optional[str] = None) -> List[McpServer]:
        """Get list of registered MCP servers."""
        stmt = select(McpServer)
        if status:
            stmt = stmt.where(McpServer.status == status)
        result = self.db_session.execute(stmt)
        return [row[0] for row in result.fetchall()]
    
    def get_server(self, server_id: int) -> Optional[McpServer]:
        """Get specific MCP server by ID."""
        return self.db_session.get(McpServer, server_id)
    
    def get_server_by_name(self, name: str) -> Optional[McpServer]:
        """Get specific MCP server by name."""
        stmt = select(McpServer).where(McpServer.name == name)
        result = self.db_session.execute(stmt).first()
        return result[0] if result else None
    
    async def update_server(self, server_id: int, updates: Dict[str, Any]) -> Optional[McpServer]:
        """Update MCP server configuration."""
        server = self.get_server(server_id)
        if not server:
            return None
        
        # Update fields
        for key, value in updates.items():
            if hasattr(server, key):
                setattr(server, key, value)
        
        server.updated_at = datetime.now(timezone.utc)
        
        # Validate updated configuration
        server_dict = {
            'name': server.name,
            'server_type': server.server_type,
            'configuration': server.configuration,
            **updates
        }
        self._validate_server_config(server_dict)
        
        self.db_session.add(server)
        self.db_session.commit()
        self.db_session.refresh(server)
        
        await self._log_server_event(
            server.id, 
            'INFO', 
            f"Server '{server.name}' updated",
            {'operation': 'update_server', 'updated_fields': list(updates.keys())}
        )
        
        return server
    
    async def delete_server(self, server_id: int) -> bool:
        """Delete MCP server and cleanup connections."""
        server = self.get_server(server_id)
        if not server:
            return False
        
        # Cleanup active connections
        if server_id in self._connection_pools:
            del self._connection_pools[server_id]
        
        # Remove from database
        self.db_session.delete(server)
        self.db_session.commit()
        
        logger.info(f"Deleted MCP server '{server.name}' (ID: {server_id})")
        return True