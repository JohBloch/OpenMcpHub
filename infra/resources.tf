#############################################
# Terraform stack (EXPERIMENTAL / DEPRECATED)
# -------------------------------------------
# Primary IaC for this project is now Bicep (see infra/main.bicep).
# This Terraform configuration is retained temporarily for reference
# and will be removed after parity validation. Do NOT add new changes
# here without mirroring them in Bicep.
#############################################

# Resource Group
resource "azurerm_resource_group" "main" {
  name     = "${local.resource_prefix}-rg"
  location = var.location
  tags     = local.common_tags
}

# Key Vault for secure configuration
resource "azurerm_key_vault" "main" {
  name                        = "${local.resource_prefix}-kv"
  location                    = azurerm_resource_group.main.location
  resource_group_name         = azurerm_resource_group.main.name
  enabled_for_disk_encryption = true
  tenant_id                   = data.azurerm_client_config.current.tenant_id
  soft_delete_retention_days  = 7
  purge_protection_enabled    = false
  enable_rbac_authorization   = true

  sku_name = "standard"

  network_acls {
    default_action = "Allow"
    bypass         = "AzureServices"
  }

  tags = local.common_tags
}

# MariaDB Database Server
resource "azurerm_mariadb_server" "main" {
  name                = "${local.resource_prefix}-db"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name

  administrator_login          = var.database_admin_login
  administrator_login_password = random_password.database_admin_password.result

  sku_name   = var.database_sku
  storage_mb = 51200
  version    = "10.3"

  auto_grow_enabled                 = true
  backup_retention_days             = 7
  geo_redundant_backup_enabled      = false
  infrastructure_encryption_enabled = false
  public_network_access_enabled     = true
  ssl_enforcement_enabled           = true
  ssl_minimal_tls_version_enforced  = "TLS1_2"

  tags = local.common_tags
}

# Database firewall rule for Azure services
resource "azurerm_mariadb_firewall_rule" "azure_services" {
  name                = "AllowAzureServices"
  resource_group_name = azurerm_resource_group.main.name
  server_name         = azurerm_mariadb_server.main.name
  start_ip_address    = "0.0.0.0"
  end_ip_address      = "0.0.0.0"
}

# Database firewall rules for allowed IP ranges
resource "azurerm_mariadb_firewall_rule" "allowed_ranges" {
  count               = length(var.allowed_ip_ranges)
  name                = "AllowedRange${count.index}"
  resource_group_name = azurerm_resource_group.main.name
  server_name         = azurerm_mariadb_server.main.name
  start_ip_address    = split("/", var.allowed_ip_ranges[count.index])[0]
  end_ip_address      = split("/", var.allowed_ip_ranges[count.index])[0]
}

# MariaDB Database
resource "azurerm_mariadb_database" "main" {
  name                = "mcphub"
  resource_group_name = azurerm_resource_group.main.name
  server_name         = azurerm_mariadb_server.main.name
  charset             = "utf8"
  collation           = "utf8_unicode_ci"
}

# Log Analytics Workspace for monitoring
resource "azurerm_log_analytics_workspace" "main" {
  name                = "${local.resource_prefix}-logs"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  sku                 = "PerGB2018"
  retention_in_days   = 30

  tags = local.common_tags
}

# Application Insights
resource "azurerm_application_insights" "main" {
  name                = "${local.resource_prefix}-ai"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  workspace_id        = azurerm_log_analytics_workspace.main.id
  application_type    = "web"

  tags = local.common_tags
}

# App Service Plan
resource "azurerm_service_plan" "main" {
  name                = "${local.resource_prefix}-asp"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  os_type             = "Linux"
  sku_name            = var.app_service_plan_sku

  tags = local.common_tags
}

# App Service for Backend
resource "azurerm_linux_web_app" "backend" {
  name                = "${local.resource_prefix}-backend"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_service_plan.main.location
  service_plan_id     = azurerm_service_plan.main.id

  site_config {
    always_on = var.app_service_plan_sku != "B1" ? true : false

    application_stack {
      python_version = "3.11"
    }

    cors {
      allowed_origins     = ["https://${local.resource_prefix}-frontend.azurewebsites.net", "http://localhost:3000"]
      support_credentials = true
    }
  }

  app_settings = {
    "WEBSITES_ENABLE_APP_SERVICE_STORAGE" = "false"
    "WEBSITES_PORT"                       = "8000"
    "SCM_DO_BUILD_DURING_DEPLOYMENT"     = "true"
    
    # Application settings
  # Corrected connection string (user:password@host). Consider using a Key Vault reference instead of embedding the password.
  "DATABASE_URL"                        = "mysql+pymysql://${var.database_admin_login}:${random_password.database_admin_password.result}@${azurerm_mariadb_server.main.fqdn}:3306/${azurerm_mariadb_database.main.name}?ssl_ca=/opt/ssl/BaltimoreCyberTrustRoot.crt.pem"
    "AZURE_KEY_VAULT_URL"                 = azurerm_key_vault.main.vault_uri
    "APPLICATIONINSIGHTS_CONNECTION_STRING" = azurerm_application_insights.main.connection_string
    "ENABLE_METRICS"                      = "true"
    "ENABLE_TRACING"                      = "true"
    
    # MCP Server Configuration
    "KAFKA_BOOTSTRAP_SERVERS"             = "localhost:9092"
    "KAFKA_SECURITY_PROTOCOL"             = "PLAINTEXT"
  }

  identity {
    type = "SystemAssigned"
  }

  logs {
    detailed_error_messages = true
    failed_request_tracing  = true
    
    application_logs {
      file_system_level = "Information"
    }

    http_logs {
      file_system {
        retention_in_days = 7
        retention_in_mb   = 100
      }
    }
  }

  tags = local.common_tags
}

# App Service for Frontend
resource "azurerm_linux_web_app" "frontend" {
  name                = "${local.resource_prefix}-frontend"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_service_plan.main.location
  service_plan_id     = azurerm_service_plan.main.id

  site_config {
    always_on = var.app_service_plan_sku != "B1" ? true : false

    application_stack {
      node_version = "18-lts"
    }
  }

  app_settings = {
    "WEBSITES_ENABLE_APP_SERVICE_STORAGE" = "false"
    "WEBSITES_PORT"                       = "3000"
    "SCM_DO_BUILD_DURING_DEPLOYMENT"     = "true"
    
    # Frontend configuration
    "REACT_APP_API_BASE_URL"              = "https://${azurerm_linux_web_app.backend.default_hostname}/api/v1"
    "NODE_ENV"                            = "production"
  }

  tags = local.common_tags
}

# Key Vault access policy for backend app
resource "azurerm_key_vault_access_policy" "backend_app" {
  key_vault_id = azurerm_key_vault.main.id
  tenant_id    = data.azurerm_client_config.current.tenant_id
  object_id    = azurerm_linux_web_app.backend.identity[0].principal_id

  secret_permissions = [
    "Get",
    "List"
  ]
}

# Store database password in Key Vault
resource "azurerm_key_vault_secret" "database_password" {
  name         = "database-admin-password"
  value        = random_password.database_admin_password.result
  key_vault_id = azurerm_key_vault.main.id

  depends_on = [azurerm_key_vault_access_policy.backend_app]
}

# Store database connection string in Key Vault
resource "azurerm_key_vault_secret" "database_connection_string" {
  name         = "database-connection-string"
  value        = "mysql+pymysql://${var.database_admin_login}@${azurerm_mariadb_server.main.name}:${random_password.database_admin_password.result}@${azurerm_mariadb_server.main.fqdn}:3306/${azurerm_mariadb_database.main.name}?ssl_ca=/opt/ssl/BaltimoreCyberTrustRoot.crt.pem"
  key_vault_id = azurerm_key_vault.main.id

  depends_on = [azurerm_key_vault_access_policy.backend_app]
}