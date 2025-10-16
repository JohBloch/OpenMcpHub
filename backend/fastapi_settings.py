"""Minimal settings for FastAPI components (decoupled from Flask app).
Reads environment variables and provides defaults required by database and MCP services.
"""
from pydantic import BaseModel
import os


class Settings(BaseModel):
    database_url: str = os.getenv("DATABASE_URL", "mysql+pymysql://root:password@database:3306/mcphub")
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    mcp_server_timeout: int = int(os.getenv("MCP_SERVER_TIMEOUT", "30"))
    mcp_max_concurrent_connections: int = int(os.getenv("MCP_MAX_CONCURRENT", "10"))
    kafka_bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")


settings = Settings()
