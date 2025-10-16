import os
from typing import Optional
from pydantic_settings import BaseSettings
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
from azure.keyvault.secrets import SecretClient
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """
    Application configuration with Azure Key Vault integration.
    Follows Azure best practices for secure configuration management.
    """
    
    # Basic Flask configuration
    flask_env: str = "production"
    debug: bool = False
    secret_key: str = "dev-secret-change-in-production"
    
    # Database configuration
    database_url: str = "mysql+pymysql://root:password@localhost:3306/mcphub"
    database_pool_size: int = 10
    database_pool_timeout: int = 30
    database_pool_recycle: int = 3600
    
    # Azure configuration
    azure_key_vault_url: Optional[str] = None
    azure_managed_identity_client_id: Optional[str] = None
    
    # MCP Server configuration
    mcp_server_timeout: int = 30
    mcp_max_concurrent_connections: int = 10
    
    # Kafka configuration (for Confluent Kafka MCP)
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_security_protocol: str = "PLAINTEXT"
    
    # Confluence configuration
    confluence_base_url: Optional[str] = None
    
    # CORS configuration
    cors_origins: list[str] = [
        "http://localhost:3000", "https://localhost:3000",
        "http://localhost:4200", "https://localhost:4200"
    ]
    
    # Monitoring
    enable_metrics: bool = True
    enable_tracing: bool = True

    # OIDC / OAuth2 (SSO)
    oidc_tenant_id: Optional[str] = None
    oidc_issuer: Optional[str] = None  # e.g., https://login.microsoftonline.com/<TENANT_ID>/v2.0
    oidc_audience: Optional[str] = None  # e.g., api://<BACKEND_APP_ID> or Application ID URI
    oidc_allowed_issuers: list[str] = []
    enable_local_login: bool = True  # allow local/dev tokens as fallback
    user_allowed_group_ids: list[str] = []  # optional AD group GUIDs
    app_allowed_roles: list[str] = []  # optional app roles for client credentials
    admin_group_ids: list[str] = []  # optional groups that bypass per-server ACLs
    
    class Config:
        env_file = ".env"
        case_sensitive = False


class AzureKeyVaultConfig:
    """
    Azure Key Vault integration for secure secret management.
    Uses Managed Identity when running in Azure, falls back to DefaultAzureCredential for local development.
    """
    
    def __init__(self, key_vault_url: str, managed_identity_client_id: Optional[str] = None):
        self.key_vault_url = key_vault_url
        self.managed_identity_client_id = managed_identity_client_id
        self._credential = None
        self._secret_client = None
    
    @property
    def credential(self):
        """Get Azure credential with preference for Managed Identity in Azure environments."""
        if self._credential is None:
            try:
                if self.managed_identity_client_id and os.getenv('AZURE_CLIENT_ID'):
                    # Use Managed Identity when running in Azure
                    self._credential = ManagedIdentityCredential(
                        client_id=self.managed_identity_client_id
                    )
                    logger.info("Using Managed Identity for authentication")
                else:
                    # Use DefaultAzureCredential for local development
                    self._credential = DefaultAzureCredential()
                    logger.info("Using DefaultAzureCredential for authentication")
            except Exception as e:
                logger.error(f"Failed to initialize Azure credential: {e}")
                raise
        return self._credential
    
    @property
    def secret_client(self):
        """Get Azure Key Vault SecretClient with retry logic."""
        if self._secret_client is None:
            try:
                self._secret_client = SecretClient(
                    vault_url=self.key_vault_url,
                    credential=self.credential
                )
            except Exception as e:
                logger.error(f"Failed to initialize Key Vault client: {e}")
                raise
        return self._secret_client
    
    def get_secret(self, secret_name: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get secret from Azure Key Vault with fallback to environment variables.
        Implements retry logic and proper error handling.
        """
        try:
            # First try Key Vault
            secret = self.secret_client.get_secret(secret_name)
            logger.debug(f"Retrieved secret '{secret_name}' from Key Vault")
            return secret.value
        except Exception as e:
            logger.warning(f"Failed to retrieve secret '{secret_name}' from Key Vault: {e}")
            
            # Fallback to environment variable
            env_value = os.getenv(secret_name.upper().replace('-', '_'))
            if env_value:
                logger.debug(f"Using environment variable for '{secret_name}'")
                return env_value
            
            # Return default if provided
            if default is not None:
                logger.debug(f"Using default value for '{secret_name}'")
                return default
            
            logger.error(f"Secret '{secret_name}' not found in Key Vault or environment")
            return None


def get_settings() -> Settings:
    """
    Get application settings with Azure Key Vault integration.
    Automatically loads secrets from Key Vault when available.
    """
    settings = Settings()
    
    # Initialize Key Vault if configured
    if settings.azure_key_vault_url:
        try:
            kv_config = AzureKeyVaultConfig(
                key_vault_url=settings.azure_key_vault_url,
                managed_identity_client_id=settings.azure_managed_identity_client_id
            )
            
            # Override settings with Key Vault secrets
            database_password = kv_config.get_secret("database-password")
            if database_password:
                # Update database URL with secret password
                db_url_parts = settings.database_url.split('@')
                if len(db_url_parts) == 2:
                    user_pass, host_db = db_url_parts
                    if ':' in user_pass:
                        protocol_user, _ = user_pass.rsplit(':', 1)
                        settings.database_url = f"{protocol_user}:{database_password}@{host_db}"
            
            # Get other secrets
            secret_key = kv_config.get_secret("flask-secret-key")
            if secret_key:
                settings.secret_key = secret_key
            
            kafka_password = kv_config.get_secret("kafka-password")
            if kafka_password:
                # Store for later use in Kafka configuration
                os.environ['KAFKA_PASSWORD'] = kafka_password
            
            confluence_token = kv_config.get_secret("confluence-api-token")
            if confluence_token:
                os.environ['CONFLUENCE_API_TOKEN'] = confluence_token
                
        except Exception as e:
            logger.error(f"Failed to initialize Key Vault configuration: {e}")
            logger.warning("Continuing with environment-based configuration")
    
    return settings


# Global settings instance
settings = get_settings()