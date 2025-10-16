# Output values
output "resource_group_name" {
  description = "Name of the resource group"
  value       = azurerm_resource_group.main.name
}

output "key_vault_uri" {
  description = "URI of the Key Vault"
  value       = azurerm_key_vault.main.vault_uri
}

output "database_fqdn" {
  description = "FQDN of the MariaDB server"
  value       = azurerm_mariadb_server.main.fqdn
}

output "database_name" {
  description = "Name of the database"
  value       = azurerm_mariadb_database.main.name
}

output "backend_url" {
  description = "URL of the backend application"
  value       = "https://${azurerm_linux_web_app.backend.default_hostname}"
}

output "frontend_url" {
  description = "URL of the frontend application"
  value       = "https://${azurerm_linux_web_app.frontend.default_hostname}"
}

output "application_insights_connection_string" {
  description = "Application Insights connection string"
  value       = azurerm_application_insights.main.connection_string
  sensitive   = true
}

output "backend_identity_principal_id" {
  description = "Principal ID of the backend app's managed identity"
  value       = azurerm_linux_web_app.backend.identity[0].principal_id
}

output "log_analytics_workspace_id" {
  description = "ID of the Log Analytics workspace"
  value       = azurerm_log_analytics_workspace.main.id
}