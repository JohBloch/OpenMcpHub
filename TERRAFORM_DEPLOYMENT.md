# Terraform Deployment Guide

## Prerequisites

1. **Install Terraform**:
   ```powershell
   winget install Hashicorp.Terraform
   ```

2. **Install Azure CLI**:
   ```powershell
   winget install Microsoft.AzureCLI
   ```

3. **Login to Azure**:
   ```powershell
   az login
   ```

## Deployment Steps

### 1. Initialize Terraform
```powershell
cd infra
terraform init
```

### 2. Create terraform.tfvars
```powershell
# Copy example file
Copy-Item terraform.tfvars.example terraform.tfvars

# Edit with your values
notepad terraform.tfvars
```

Example `terraform.tfvars`:
```hcl
app_name             = "mcphub"
location             = "West Europe"
environment          = "dev"
app_service_plan_sku = "B1"
database_sku         = "B_Gen5_1"
database_admin_login = "mcphubadmin"
allowed_ip_ranges    = ["203.0.113.0/24"]  # Your IP range
```

### 3. Validate Configuration
```powershell
terraform validate
```

### 4. Plan Deployment
```powershell
terraform plan
```

### 5. Deploy Infrastructure
```powershell
terraform apply -auto-approve
```

## Post-Deployment

### 1. Get Outputs
```powershell
terraform output
```

### 2. Set App Settings
The following outputs are important for your application:
- `backend_url`: Your backend API URL
- `frontend_url`: Your frontend URL
- `key_vault_uri`: Key Vault for secrets
- `database_fqdn`: Database connection string

### 3. Deploy Applications

Using Azure Developer CLI:
```powershell
# From project root
azd up
```

Or manually via Azure CLI:
```powershell
# Deploy backend
az webapp deployment source config \
  --name $(terraform output -raw backend_app_name) \
  --resource-group $(terraform output -raw resource_group_name) \
  --repo-url https://github.com/JohBloch/OpenMcpHub \
  --branch main \
  --manual-integration
```

## Environment Management

### Development
```hcl
# terraform.tfvars
environment = "dev"
app_service_plan_sku = "B1"
database_sku = "B_Gen5_1"
```

### Production
```hcl
# terraform.tfvars
environment = "prod"
app_service_plan_sku = "P1v3"
database_sku = "GP_Gen5_4"
allowed_ip_ranges = ["10.0.0.0/8", "172.16.0.0/12"]
```

## Useful Commands

### Show Current State
```powershell
terraform show
```

### List Resources
```powershell
terraform state list
```

### Destroy Infrastructure
```powershell
terraform destroy
```

### Format Code
```powershell
terraform fmt
```

## Troubleshooting

### Common Issues

1. **Authentication Error**:
   ```powershell
   az login
   az account set --subscription "your-subscription-id"
   ```

2. **Resource Conflicts**:
   ```powershell
   terraform import azurerm_resource_group.main /subscriptions/{subscription-id}/resourceGroups/{rg-name}
   ```

3. **State Lock**:
   ```powershell
   terraform force-unlock {lock-id}
   ```

### Validation Checklist

- ✅ Terraform version >= 1.0
- ✅ Azure CLI logged in
- ✅ Subscription permissions
- ✅ Resource names available
- ✅ Network access configured

## Security Best Practices

1. **Store terraform.tfvars securely** (never commit to Git)
2. **Use Azure Key Vault** for sensitive configuration
3. **Enable Managed Identity** for App Services
4. **Configure firewall rules** for database access
5. **Use HTTPS** for all web applications

## Monitoring

After deployment, monitor your resources:

1. **Application Insights**: Monitor application performance
2. **Log Analytics**: Centralized logging
3. **Azure Monitor**: Infrastructure metrics
4. **Key Vault**: Access logs

## Portal Links

After successful deployment, visit:
- [Azure Portal](https://portal.azure.com/)
- Resource Group: `{app_name}-{environment}-rg`
- Web Apps: `{app_name}-{environment}-backend` and `{app_name}-{environment}-frontend`