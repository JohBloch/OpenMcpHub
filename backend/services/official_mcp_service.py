"""
Official MCP Server Registry and Management Service.
Handles discovery, installation, and configuration of official MCP servers.
"""

import yaml
import asyncio
import httpx
from pathlib import Path
from typing import Dict, List, Optional, Any
from sqlmodel import Session, select
from datetime import datetime, timezone

from ..models.sqlmodel_models import McpServer, McpServerCreate, McpServerType, McpServerStatus
from ..database import get_engine


class OfficialMcpServerRegistry:
    """Registry for managing official MCP servers."""
    
    def __init__(self, config_path: str = "config/mcp_servers.yml"):
        self.config_path = Path(config_path)
        self._servers_config = None
        self._load_config()
    
    def _load_config(self):
        """Load MCP servers configuration from YAML file."""
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._servers_config = yaml.safe_load(f)
        else:
            self._servers_config = {"servers": {}, "categories": {}, "default_servers": []}
    
    @property
    def servers_config(self) -> Dict[str, Any]:
        """Get servers configuration."""
        if self._servers_config is None:
            self._load_config()
        return self._servers_config
    
    def get_official_servers(self) -> Dict[str, Dict[str, Any]]:
        """Get all official MCP servers from configuration."""
        return {
            name: config for name, config in self.servers_config.get("servers", {}).items()
            if config.get("status") == "official"
        }
    
    def get_community_servers(self) -> Dict[str, Dict[str, Any]]:
        """Get all community MCP servers from configuration."""
        return {
            name: config for name, config in self.servers_config.get("servers", {}).items()
            if config.get("status") == "community"
        }
    
    def get_server_config(self, server_name: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific server."""
        return self.servers_config.get("servers", {}).get(server_name)
    
    def get_categories(self) -> Dict[str, Dict[str, Any]]:
        """Get server categories for UI organization."""
        return self.servers_config.get("categories", {})
    
    def get_servers_by_category(self, category: str) -> Dict[str, Dict[str, Any]]:
        """Get all servers in a specific category."""
        return {
            name: config for name, config in self.servers_config.get("servers", {}).items()
            if config.get("category") == category
        }
    
    async def check_server_availability(self, server_name: str) -> Dict[str, Any]:
        """Check if an official server is available and get its status."""
        config = self.get_server_config(server_name)
        if not config:
            return {"available": False, "error": "Server not found in registry"}
        
        result = {
            "available": False,
            "server_name": server_name,
            "config": config,
            "status": "unknown",
            "version": None,
            "repository_status": None
        }
        
        try:
            # Check repository availability
            if config.get("repository"):
                repo_url = config["repository"]
                if repo_url.startswith("https://github.com/"):
                    # Convert to API URL
                    repo_path = repo_url.replace("https://github.com/", "").rstrip("/")
                    api_url = f"https://api.github.com/repos/{repo_path}"
                    
                    async with httpx.AsyncClient() as client:
                        response = await client.get(api_url, timeout=10.0)
                        if response.status_code == 200:
                            repo_info = response.json()
                            result["repository_status"] = "active"
                            result["available"] = True
                            result["status"] = "available"
                            
                            # Get latest release if available
                            releases_url = f"{api_url}/releases/latest"
                            try:
                                release_response = await client.get(releases_url, timeout=5.0)
                                if release_response.status_code == 200:
                                    release_info = release_response.json()
                                    result["version"] = release_info.get("tag_name")
                            except Exception:
                                pass  # No releases or error getting release info
                        else:
                            result["repository_status"] = f"HTTP {response.status_code}"
                            result["status"] = "repository_unavailable"
            
            # For npm packages, we could also check npm registry
            if config.get("installation", {}).get("method") == "npm":
                package_name = config["installation"].get("package")
                if package_name:
                    npm_url = f"https://registry.npmjs.org/{package_name}"
                    async with httpx.AsyncClient() as client:
                        try:
                            response = await client.get(npm_url, timeout=10.0)
                            if response.status_code == 200:
                                npm_info = response.json()
                                result["npm_status"] = "available"
                                result["version"] = npm_info.get("dist-tags", {}).get("latest")
                                result["available"] = True
                                result["status"] = "available"
                            else:
                                result["npm_status"] = f"HTTP {response.status_code}"
                        except Exception as e:
                            result["npm_status"] = f"error: {str(e)}"
        
        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
        
        return result


class OfficialMcpServerService:
    """Service for managing official MCP servers in the database."""
    
    def __init__(self):
        self.registry = OfficialMcpServerRegistry()
        self.engine = get_engine()
    
    async def sync_official_servers(self) -> Dict[str, Any]:
        """Sync official servers from registry to database."""
        results = {
            "synced": [],
            "errors": [],
            "updated": 0,
            "created": 0
        }
        
        official_servers = self.registry.get_official_servers()
        
        with Session(self.engine) as session:
            for server_name, config in official_servers.items():
                try:
                    # Check if server already exists
                    statement = select(McpServer).where(McpServer.name == server_name)
                    existing_server = session.execute(statement).first()
                    
                    # Prepare server data
                    server_data = {
                        "name": server_name,
                        "description": config.get("description", ""),
                        "server_type": self._map_config_type_to_enum(config.get("type", "custom")),
                        "configuration": self._prepare_default_config(config),
                        "endpoint_url": config.get("installation", {}).get("endpoint"),
                        "status": McpServerStatus.INACTIVE,
                        "is_official": True,
                        "repository_url": config.get("repository"),
                        "installation_method": config.get("installation", {}).get("method"),
                        "package_name": config.get("installation", {}).get("package"),
                    }
                    
                    if existing_server:
                        # Update existing server
                        for key, value in server_data.items():
                            if hasattr(existing_server, key) and value is not None:
                                setattr(existing_server, key, value)
                        existing_server.updated_at = datetime.now(timezone.utc)
                        results["updated"] += 1
                    else:
                        # Create new server
                        server_data["created_at"] = datetime.now(timezone.utc)
                        server_data["updated_at"] = datetime.now(timezone.utc)
                        new_server = McpServer(**server_data)
                        session.add(new_server)
                        results["created"] += 1
                    
                    results["synced"].append(server_name)
                    
                except Exception as e:
                    results["errors"].append({
                        "server": server_name,
                        "error": str(e)
                    })
            
            session.commit()
        
        return results
    
    def _map_config_type_to_enum(self, config_type: str) -> McpServerType:
        """Map configuration type to SQLModel enum."""
        type_mapping = {
            "kafka": McpServerType.KAFKA,
            "messaging": McpServerType.MESSAGING,
            "database": McpServerType.DATABASE,
            "filesystem": McpServerType.FILESYSTEM,
            "file": McpServerType.FILE,
            "knowledge": McpServerType.KNOWLEDGE,
            "confluence": McpServerType.CONFLUENCE,
            "api": McpServerType.API,
            "monitoring": McpServerType.MONITORING,
        }
        return type_mapping.get(config_type, McpServerType.CUSTOM)
    
    def _prepare_default_config(self, server_config: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare default configuration for a server."""
        config = {}
        
        # Add configuration template
        if "configuration" in server_config:
            config.update(server_config["configuration"])
        
        # Add installation info
        if "installation" in server_config:
            config["installation"] = server_config["installation"]
        
        # Add capabilities
        if "capabilities" in server_config:
            config["capabilities"] = server_config["capabilities"]
        
        return config
    
    async def get_official_server_status(self, server_name: str) -> Optional[Dict[str, Any]]:
        """Get status of an official server."""
        return await self.registry.check_server_availability(server_name)
    
    async def install_official_server(self, server_name: str, custom_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Install and configure an official MCP server."""
        server_config = self.registry.get_server_config(server_name)
        if not server_config:
            return {"success": False, "error": "Server not found in registry"}
        
        try:
            with Session(self.engine) as session:
                # Get or create server record
                statement = select(McpServer).where(McpServer.name == server_name)
                server = session.execute(statement).first()
                
                if not server:
                    # Create new server
                    server_data = McpServerCreate(
                        name=server_name,
                        description=server_config.get("description", ""),
                        server_type=self._map_config_type_to_enum(server_config.get("type", "custom")),
                        configuration=custom_config or self._prepare_default_config(server_config),
                    )
                    server = McpServer(**server_data.model_dump())
                    server.is_official = True
                    server.repository_url = server_config.get("repository")
                    server.installation_method = server_config.get("installation", {}).get("method")
                    server.package_name = server_config.get("installation", {}).get("package")
                    session.add(server)
                else:
                    # Update existing server
                    if custom_config:
                        server.configuration.update(custom_config)
                    server.status = McpServerStatus.CONFIGURING
                    server.updated_at = datetime.now(timezone.utc)
                
                session.commit()
                session.refresh(server)
                
                return {
                    "success": True,
                    "server_id": server.id,
                    "message": f"Official server '{server_name}' configured successfully"
                }
        
        except Exception as e:
            return {"success": False, "error": f"Failed to install server: {str(e)}"}


# Global service instance
official_mcp_service = OfficialMcpServerService()