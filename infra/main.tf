# MCPHub Infrastructure - Terraform Configuration
terraform {
  required_version = ">= 1.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.80"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.4"
    }
  }
}

# Configure the Microsoft Azure Provider
provider "azurerm" {
  features {
    key_vault {
      purge_soft_delete_on_destroy    = true
      recover_soft_deleted_key_vaults = true
    }
  }
}

# Data sources
data "azurerm_client_config" "current" {}

# Random password for database
resource "random_password" "database_admin_password" {
  length  = 16
  special = true
}

# Variables
variable "app_name" {
  description = "The name of the MCPHub application"
  type        = string
  default     = "mcphub"
}

variable "location" {
  description = "The Azure region for all resources"
  type        = string
  default     = "West Europe"
}

variable "environment" {
  description = "The environment (dev, staging, prod)"
  type        = string
  default     = "dev"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "app_service_plan_sku" {
  description = "The SKU for the App Service Plan"
  type        = string
  default     = "B1"
  validation {
    condition     = contains(["B1", "B2", "S1", "S2", "P1v3", "P2v3"], var.app_service_plan_sku)
    error_message = "App Service Plan SKU must be one of: B1, B2, S1, S2, P1v3, P2v3."
  }
}

variable "database_sku" {
  description = "The SKU for the MariaDB server"
  type        = string
  default     = "B_Gen5_1"
  validation {
    condition     = contains(["B_Gen5_1", "B_Gen5_2", "GP_Gen5_2", "GP_Gen5_4"], var.database_sku)
    error_message = "Database SKU must be one of: B_Gen5_1, B_Gen5_2, GP_Gen5_2, GP_Gen5_4."
  }
}

variable "database_admin_login" {
  description = "MariaDB administrator login name"
  type        = string
  default     = "mcphubadmin"
}

variable "allowed_ip_ranges" {
  description = "Allowed IP ranges for database access (CIDR format)"
  type        = list(string)
  default     = []
}

# Local values
locals {
  resource_prefix = "${var.app_name}-${var.environment}"
  common_tags = {
    Application = var.app_name
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}