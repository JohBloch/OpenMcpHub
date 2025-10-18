"""
SQLModel-based database models for MCPHub application.
Modern, type-safe models with automatic API schema generation.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from enum import Enum

from sqlmodel import SQLModel, Field, Relationship, Column, JSON
from sqlalchemy import Text, Index


class McpServerType(str, Enum):
    """Supported MCP server types."""
    FILE = "file"
    DATABASE = "database" 
    KAFKA = "kafka"
    CONFLUENCE = "confluence"
    MESSAGING = "messaging"
    KNOWLEDGE = "knowledge"
    FILESYSTEM = "filesystem"
    MONITORING = "monitoring"
    API = "api"
    CUSTOM = "custom"


class McpServerStatus(str, Enum):
    """MCP server status states."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    CONFIGURING = "configuring"


# Base models for API
class McpServerBase(SQLModel):
    """Base MCP server model for API operations."""
    name: str = Field(index=True, unique=True, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    server_type: McpServerType = Field(index=True)
    configuration: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    # Optional per-server ACL: list of Entra AD group IDs (GUIDs) allowed to access this server.
    # If empty or null, server is visible to any authenticated user (unless constrained elsewhere).
    allowed_group_ids: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    endpoint_url: Optional[str] = Field(default=None, max_length=500)
    port: Optional[int] = Field(default=None, ge=1, le=65535)
    use_ssl: bool = Field(default=True)
    auth_type: Optional[str] = Field(default=None, max_length=50)
    timeout_seconds: int = Field(default=30, ge=1, le=300)
    max_connections: int = Field(default=5, ge=1, le=100)
    retry_attempts: int = Field(default=3, ge=1, le=10)
    health_check_interval: int = Field(default=60, ge=10, le=3600)


class McpServerCreate(McpServerBase):
    """Model for creating new MCP servers."""
    pass


class McpServerUpdate(SQLModel):
    """Model for updating MCP servers."""
    description: Optional[str] = Field(default=None, max_length=1000)
    configuration: Optional[Dict[str, Any]] = Field(default=None)
    endpoint_url: Optional[str] = Field(default=None, max_length=500)
    port: Optional[int] = Field(default=None, ge=1, le=65535)
    use_ssl: Optional[bool] = Field(default=None)
    auth_type: Optional[str] = Field(default=None, max_length=50)
    timeout_seconds: Optional[int] = Field(default=None, ge=1, le=300)
    max_connections: Optional[int] = Field(default=None, ge=1, le=100)
    retry_attempts: Optional[int] = Field(default=None, ge=1, le=10)
    health_check_interval: Optional[int] = Field(default=None, ge=10, le=3600)


class McpServer(McpServerBase, table=True):
    """MCP Server database model with relationships."""
    __tablename__ = "mcp_servers"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    status: McpServerStatus = Field(default=McpServerStatus.INACTIVE, index=True)
    
    # Security
    credentials_key_vault_ref: Optional[str] = Field(default=None, max_length=500)
    
    # Official server support
    is_official: bool = Field(default=False, index=True)
    repository_url: Optional[str] = Field(default=None, max_length=500)
    installation_method: Optional[str] = Field(default=None, max_length=50)  # npm, remote, docker, etc.
    package_name: Optional[str] = Field(default=None, max_length=255)
    package_version: Optional[str] = Field(default=None, max_length=50)
    
    # Timestamps
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        index=True
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)}
    )
    created_by: Optional[str] = Field(default=None, max_length=255)
    
    # Relationships
    connections: List["McpConnection"] = Relationship(
        back_populates="server",
        cascade_delete=True
    )
    logs: List["McpServerLog"] = Relationship(
        back_populates="server",
        cascade_delete=True
    )

    # Health check tracking
    last_health_check_at: Optional[datetime] = Field(default=None, index=True)
    last_health_ok: Optional[bool] = Field(default=None, index=True)


class McpServerPublic(McpServerBase):
    """Public MCP server model for API responses."""
    id: int
    status: McpServerStatus
    is_official: bool
    repository_url: Optional[str] = None
    installation_method: Optional[str] = None
    package_name: Optional[str] = None
    package_version: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None


class McpConnectionBase(SQLModel):
    """Base connection model."""
    connection_id: str = Field(index=True, unique=True, max_length=255)
    client_ip: Optional[str] = Field(default=None, max_length=45)
    user_agent: Optional[str] = Field(default=None, max_length=500)
    protocol_version: Optional[str] = Field(default=None, max_length=50)
    status: str = Field(default="connecting", index=True, max_length=50)
    bytes_sent: int = Field(default=0, ge=0)
    bytes_received: int = Field(default=0, ge=0)


class McpConnection(McpConnectionBase, table=True):
    """Active MCP connections tracking."""
    __tablename__ = "mcp_connections"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    server_id: int = Field(foreign_key="mcp_servers.id", index=True)
    
    # Timestamps
    last_activity: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    connected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    disconnected_at: Optional[datetime] = Field(default=None)
    
    # Relationship
    server: McpServer = Relationship(back_populates="connections")


class McpConnectionPublic(McpConnectionBase):
    """Public connection model for API responses."""
    id: int
    server_id: int
    last_activity: datetime
    connected_at: datetime
    disconnected_at: Optional[datetime] = None


class McpServerLogBase(SQLModel):
    """Base log model."""
    level: str = Field(index=True, max_length=20)
    message: str
    request_id: Optional[str] = Field(default=None, index=True, max_length=255)
    operation: Optional[str] = Field(default=None, index=True, max_length=255)
    duration_ms: Optional[int] = Field(default=None, ge=0)
    error_code: Optional[str] = Field(default=None, max_length=50)
    error_type: Optional[str] = Field(default=None, max_length=255)
    source: Optional[str] = Field(default=None, max_length=255)


class McpServerLog(McpServerLogBase, table=True):
    """MCP server operation logs."""
    __tablename__ = "mcp_server_logs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    server_id: int = Field(foreign_key="mcp_servers.id", index=True)
    
    # Extended fields for database storage
    details: Optional[str] = Field(default=None, sa_column=Column(Text))
    stack_trace: Optional[str] = Field(default=None, sa_column=Column(Text))
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        index=True
    )
    
    # Relationship
    server: McpServer = Relationship(back_populates="logs")


class McpServerLogPublic(McpServerLogBase):
    """Public log model for API responses."""
    id: int
    server_id: int
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime


class ConfigurationBase(SQLModel):
    """Base configuration model."""
    key: str = Field(index=True, unique=True, max_length=255)
    value: str
    description: Optional[str] = Field(default=None)
    config_type: str = Field(default="string", max_length=50)
    is_encrypted: bool = Field(default=False)


class Configuration(ConfigurationBase, table=True):
    """Global application configuration."""
    __tablename__ = "configurations"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)}
    )
    created_by: Optional[str] = Field(default=None, max_length=255)

    def get_typed_value(self) -> Any:
        """Get value converted to appropriate type."""
        if self.config_type == 'integer':
            return int(self.value)
        elif self.config_type == 'boolean':
            return self.value.lower() in ('true', '1', 'yes', 'on')
        elif self.config_type == 'json':
            import json
            return json.loads(self.value)
        else:
            return self.value


class ConfigurationPublic(ConfigurationBase):
    """Public configuration model for API responses."""
    id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None


# --- Schema Catalog Models ---
class CatalogSource(SQLModel, table=True):
    __tablename__ = "catalog_sources"

    id: Optional[int] = Field(default=None, primary_key=True)
    server_id: int = Field(foreign_key="mcp_servers.id", index=True)
    server_name: str = Field(index=True, max_length=255)
    db_type: Optional[str] = Field(default=None, max_length=50)
    refreshed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)

    tables: List["CatalogTable"] = Relationship(back_populates="source", cascade_delete=True)


class CatalogTable(SQLModel, table=True):
    __tablename__ = "catalog_tables"

    id: Optional[int] = Field(default=None, primary_key=True)
    source_id: int = Field(foreign_key="catalog_sources.id", index=True)
    name: str = Field(index=True, max_length=255)
    schema: Optional[str] = Field(default=None, max_length=255)
    table_type: Optional[str] = Field(default=None, max_length=50)
    row_count: Optional[int] = Field(default=None, ge=0)

    source: CatalogSource = Relationship(back_populates="tables")
    columns: List["CatalogColumn"] = Relationship(back_populates="table", cascade_delete=True)


class CatalogColumn(SQLModel, table=True):
    __tablename__ = "catalog_columns"

    id: Optional[int] = Field(default=None, primary_key=True)
    table_id: int = Field(foreign_key="catalog_tables.id", index=True)
    name: str = Field(index=True, max_length=255)
    data_type: Optional[str] = Field(default=None, max_length=255)
    is_nullable: bool = Field(default=True)
    default: Optional[str] = Field(default=None, max_length=500)
    length: Optional[int] = Field(default=None, ge=0)
    numeric_precision: Optional[int] = Field(default=None, ge=0)
    numeric_scale: Optional[int] = Field(default=None, ge=0)

    table: CatalogTable = Relationship(back_populates="columns")


# API Response models
class ServerListResponse(SQLModel):
    """Response model for server list."""
    servers: List[McpServerPublic]
    total: int


class ServerResponse(SQLModel):
    """Response model for single server."""
    server: McpServerPublic


class LogListResponse(SQLModel):
    """Response model for log list."""
    logs: List[McpServerLogPublic]
    total: int
    offset: int
    limit: int


class HealthCheckResponse(SQLModel):
    """Health check response model."""
    server_id: int
    server_name: str
    healthy: bool
    status: McpServerStatus
    timestamp: datetime


class ServerTypesResponse(SQLModel):
    """Server types configuration response."""
    server_types: Dict[str, Dict[str, Any]]


class MessageResponse(SQLModel):
    """Generic message response."""
    message: str
    server: Optional[McpServerPublic] = None


class ErrorResponse(SQLModel):
    """Error response model."""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None


# Add database indexes for performance
Index("idx_mcp_servers_type_status", McpServer.server_type, McpServer.status)
Index("idx_mcp_connections_server_status", McpConnection.server_id, McpConnection.status)
Index("idx_mcp_logs_server_timestamp", McpServerLog.server_id, McpServerLog.timestamp.desc())