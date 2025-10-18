# MCPHub - MCP Server Management Platform

![CI Backend](https://github.com/JohBloch/OpenMcpHub/actions/workflows/backend-ci.yml/badge.svg)
![CI Frontend](https://github.com/JohBloch/OpenMcpHub/actions/workflows/frontend-ci.yml/badge.svg)
![CodeQL](https://github.com/JohBloch/OpenMcpHub/actions/workflows/codeql.yml/badge.svg)

En moderne, type-sikker platform til håndtering af Multiple Choice Protocol (MCP) servere bygget med **FastAPI** og **SQLModel**.

## 🚀 Funktioner

### Teknologi Stack
- **FastAPI** - Moderne, høj-performance web framework med automatisk API dokumentation
- **SQLModel** - Type-sikker ORM med Pydantic integration  
- **MariaDB** - Robust relationel database
- **Azure Integration** - Optimeret til Azure deployment med Key Vault support
- **Docker Compose** - Lokal udvikling og test miljø
- **Prometheus** - Monitoring og metrics
- **Grafana** - Visualisering af metrics
  
Note: OpenMcpUI som selvstændigt projekt er udfaset. UI’et er nu indbygget i dette repo under `frontend/` og serviceres via Docker (port 4200).

### MCP Server Support
- **File MCP Server** - Adgang til lokale filsystemer
- **Database MCP Server** - Database forbindelser og queries
- **Confluent Kafka MCP Server** - Kafka message streaming
- **Confluence MCP Server** - Atlassian Confluence content adgang

## 📋 Forudsætninger

- Python 3.11+
- Docker og Docker Compose
- Node.js 20.19+ (22 LTS anbefales, til frontend)
- Azure CLI (til deployment)

## 🏗️ Projekt Struktur

```
OpenMcpHub/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── fastapi_app.py     # Hovedapplikation  
│   │   ├── config.py          # Konfiguration
│   │   └── sqlmodel_database.py # Database setup
│   ├── models/
│   │   └── sqlmodel_models.py  # SQLModel modeller
│   ├── api/
│   │   └── fastapi_routes.py   # API endpoints
│   ├── services/
│   │   └── mcp_service.py      # Business logic
│   ├── requirements.txt        # Python dependencies
│   └── main.py                # Entry point
├── frontend/                   # Integreret Angular UI (tidl. OpenMcpUI)
├── infra/                      # Azure Bicep templates
│   ├── main.bicep             # Hovedinfrastruktur
│   └── azuredeploy.parameters.json
├── monitoring/                 # Prometheus/Grafana config
├── docker-compose.yml          # Lokal udvikling
├── Dockerfile                  # Container image
└── azure.yaml                 # Azure Developer CLI
```

> Community & governance: Se også [CONTRIBUTING](CONTRIBUTING.md), [CODE_OF_CONDUCT](CODE_OF_CONDUCT.md) og [SECURITY](SECURITY.md)

## 🛠️ Lokal Udvikling

### 🚀 Quick Start (Anbefalet)
```powershell
# Clone repository
git clone https://github.com/JohBloch/OpenMcpHub.git
cd OpenMcpHub

# Start test environment automatisk
.\start-test-environment.ps1

# Validate setup
.\validate-setup.ps1
```

### Manuel Setup
```powershell
# Start alle services
docker-compose up -d

# Test at alt virker
Invoke-RestMethod -Uri "http://localhost:8000/health"
```

📖 **Detaljeret guide**: [LOKAL_TEST_GUIDE.md](LOKAL_TEST_GUIDE.md)

# Stop services
docker-compose down
```

### 4. Lokal Python Udvikling
```powershell
cd backend

# Installer dependencies
pip install -r requirements.txt

# Start development server
python main.py
```

## 📚 API Dokumentation

### Automatisk Dokumentation
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc  
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### Vigtige Endpoints (aktuelt)

#### MCP Server Management
```http
GET    /api/v1/servers              # List alle servere
POST   /api/v1/servers              # Opret ny server
PUT    /api/v1/servers/{id}         # Opdater server
DELETE /api/v1/servers/{id}         # Slet server
POST   /api/v1/servers/seed         # Seed eksempler (idempotent, til lokal test)
GET    /api/v1/servers/status       # Overblik/sammendrag af serverstatus
```

#### Official MCP Servers (minimal)
```http
GET    /api/v1/official-servers/registry   # Returnerer tom registrering (placeholder)
```

#### Health & Monitoring
```http
GET    /health                  # Application liveness
GET    /api/v1/health           # Versioneret health
GET    /metrics                 # Prometheus metrics (hvis ENABLE_METRICS=true)
```

#### Database (lokal/dev hjælp)
```http
GET    /api/v1/db/status        # Viser database og tabeller
POST   /api/v1/db/init          # Init DB (create tables)
```

#### Auth
```http
GET    /api/v1/auth/status      # Tjek om første admin er oprettet
POST   /api/v1/auth/setup       # Éngangs bootstrap til oprettelse af første admin
POST   /api/v1/auth/login       # Login og få token (Bearer)
GET    /api/v1/auth/me          # Hent profil for nuværende token
```

### Tidsstempler
- Alle tidsstempler i svar er timezone-aware ISO 8601/RFC 3339 i UTC, fx:
  - `2025-10-16T12:34:56.789123+00:00`
  - Felter: `timestamp`, `last_updated`, `last_health_check_at`, `created_at` m.fl.

## 🔐 Første admin-bruger (bootstrap)

Første gang systemet startes, er der ingen brugere. Du skal derfor oprette en initial administrator via et éngangs “setup” endpoint. Når første bruger er oprettet, deaktiveres setup-endpointet automatisk.

Trin-for-trin med PowerShell (Windows):

1) Tjek initialiseringsstatus

```powershell
$status = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/status" -Method GET
$status
# Forventet: { "initialized": $false } første gang
```

2) Opret første admin (kun når initialized=false)

```powershell
$setupBody = @{ 
  email = "admin@example.com";
  password = "ChangeMe_123!"; # vælg en stærk adgangskode
  display_name = "Administrator"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/setup" -Method POST -ContentType "application/json" -Body $setupBody
```

3) Log ind og gem token

```powershell
$loginBody = @{ 
  email = "admin@example.com"; 
  password = "ChangeMe_123!"
} | ConvertTo-Json

$login = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $loginBody

# Afhængigt af API-svaret hedder feltet typisk 'access_token' eller 'token'
$token = $login.access_token
if (-not $token) { $token = $login.token }

$headers = @{ Authorization = "Bearer $token" }
```

4) Kald beskyttede endpoints med Bearer token

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/servers" -Headers $headers -Method GET
```

Noter og fejlhåndtering:
- Hvis `/api/v1/auth/status` returnerer `{ initialized: true }`, vil `/api/v1/auth/setup` returnere en fejl (typisk 409). Brug i stedet `/api/v1/auth/login`.
- Gem tokens sikkert. I produktion bør hemmeligheder og nøgler håndteres via sikre mekanismer (f.eks. Azure Key Vault).
- Sørg for stærke adgangskoder og mindst mulig privilegium for efterfølgende brugere.

## 🏭 Azure Deployment

### 🔥 Terraform Deployment (Legacy)
> Note: Terraform er udfaset til fordel for Bicep som primær IaC i dette projekt. Denne sektion bevares til reference for eksisterende opsætninger. Se `infra/main.bicep` og Azure Developer CLI sektionen nedenfor for anbefalet udrulning.
```powershell
# Install Terraform
winget install Hashicorp.Terraform

# Navigate til infra folder
cd infra

# Initialize Terraform
terraform init

# Konfigurer environment
Copy-Item terraform.tfvars.example terraform.tfvars
# Rediger terraform.tfvars med dine værdier

# Validate og deploy
terraform validate
terraform plan
terraform apply -auto-approve
```

### Azure Developer CLI (Alternative)
```powershell
# Install prerequisites
winget install Microsoft.AzureCLI
winget install Microsoft.Azd

# Login og deploy
az login
azd init
azd up
```

📋 **Se detaljeret guide**: [TERRAFORM_DEPLOYMENT.md](TERRAFORM_DEPLOYMENT.md)

## 🔧 Konfiguration

### Environment Variables
```bash
# Flask/FastAPI Configuration
FLASK_ENV=development
SECRET_KEY=your-secret-key

# Database Configuration  
DATABASE_URL=mysql+pymysql://user:pass@localhost:3306/mcphub

# Azure Configuration
AZURE_KEY_VAULT_URL=https://your-keyvault.vault.azure.net/
AZURE_MANAGED_IDENTITY_CLIENT_ID=your-client-id

# MCP Server Configuration
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
CONFLUENCE_BASE_URL=https://your-company.atlassian.net

# Monitoring
ENABLE_METRICS=true
ENABLE_TRACING=true

# OIDC / SSO (valgfrit, for 2 samtidige flows)
# Issuer kan automatisk bygges fra OIDC_TENANT_ID for Entra ID (v2.0), ellers angiv OIDC_ISSUER direkte
OIDC_TENANT_ID=<your-tenant-guid>
OIDC_ISSUER=https://login.microsoftonline.com/<your-tenant-guid>/v2.0
OIDC_AUDIENCE=api://<backend-app-id-or-app-uri>
# Whitelist flere issuers ved behov (kommasepareret)
OIDC_ALLOWED_ISSUERS=
# Begræns brugere til bestemte AD-gruppe GUIDs (kommasepareret)
USER_ALLOWED_GROUP_IDS=
# Begræns applikationer til bestemte app roles (kommasepareret, fx Integration.Read,Integration.Write)
APP_ALLOWED_ROLES=
# Lokal login-fallback (til tests/dev) når OIDC ikke er konfigureret
ENABLE_LOCAL_LOGIN=true
```

### OAuth2/SSO flows (to samtidige)
- Brugere: Authorization Code Flow med PKCE via SPA-klienten (Angular). Tokens bærer typisk scopes og evt. grupper/roller.
- Applikationer: Client Credentials Flow (daemon/integration). Tokens bærer typisk app roles.

Backend skelner automatisk mellem brugertokens (scp-claim) og apptokens (roles-claim) og eksponerer en Principal til endpoints. Når OIDC ikke er sat op, bruges en sikker lokal fallback til udviklingstest (kan slås fra med ENABLE_LOCAL_LOGIN=false).

### MCP Server Types Configuration

#### File MCP Server
```json
{
  "name": "Local Files",
  "server_type": "file", 
  "configuration": {
    "base_path": "/app/data/files",
    "allowed_extensions": [".txt", ".json", ".md"],
    "readonly": false
  }
}
```

Ekstra noter for POST /api/v1/servers:
- `server_type` er case-insensitive ("FILE"/"file" accepteres).
- Hvis `server_type` = `file` og `configuration.base_path` udelades, antages automatisk `"/app/data/files"`.
- Payload kan være et simpelt JSON-objekt; felter uden værdi ignoreres ved opdatering (`PUT`).

#### Database MCP Server
```json
{
  "name": "Production Database",
  "server_type": "database",
  "configuration": {
    "host": "db.example.com",
    "database": "myapp", 
    "username": "readonly_user",
    "port": 3306,
    "ssl_mode": "REQUIRED"
  }
}
```

#### Kafka MCP Server (Official Confluent)
```json
{
  "name": "Event Stream",
  "server_type": "messaging",
  "configuration": {
    "bootstrap_servers": "kafka1:9092,kafka2:9092",
    "security_protocol": "SASL_SSL",
    "sasl_mechanism": "PLAIN",
    "confluent_cloud_api_key": "your-api-key",
    "confluent_cloud_api_secret": "your-api-secret"
  },
  "is_official": true,
  "installation_method": "npm",
  "package_name": "@confluentinc/mcp-confluent"
}
```

💡 **Note**: MCPHub now uses modern Kafka KRaft mode (no Zookeeper required)

#### Confluence MCP Server
```json
{
  "name": "Company Wiki",
  "server_type": "confluence",
  "configuration": {
    "base_url": "https://company.atlassian.net",
    "username": "api-user@company.com",
    "space_key": "DEV"
  }
}
```

## 🔍 Monitoring

### Prometheus Metrics
- HTTP request metrics
- Database connection pool status
- MCP server health status
- Application performance metrics

### Grafana Dashboards
- Application overview
- Database performance  
- MCP server status
- Request/Response metrics

Access Grafana: http://localhost:3001 (admin/admin)

## 🧪 Testing

### Backend Tests
```powershell
cd backend

# Run tests with coverage
pytest --cov=. --cov-report=term-missing
```

### Coverage
- CI publicerer coverage-artifacts for både backend (pytest-cov) og frontend (Karma) i workflow runs.
- Overvej Codecov for badges og historik, hvis ønsket.

### API Testing
```powershell
# Test API endpoints
httpx POST localhost:8000/api/v1/servers \
  Content-Type:application/json \
  Authorization:"Bearer your-token" \
  < test-server.json
```

Eksempel med PowerShell til seed og list:
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/servers/seed" -Method POST
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/servers" -Method GET
```

## 🔒 Sikkerhed

### Authentication
- JWT-baseret authentication
- Azure Managed Identity support
- API key authentication til services

### Configuration Security
- Azure Key Vault integration
- Environment-baseret secrets
- Sikker credential storage

### Network Security
- HTTPS enforcement
- CORS konfiguration
- Trusted host validation

## 📊 Performance

### Database Optimization
- Connection pooling
- Query optimization
- Index strategier
- Async database queries

### API Performance  
- Async/await support
- Request/Response caching
- Connection reuse
- Monitoring og alerting

## 🤝 Bidrag

1. Fork repositoriet
2. Opret en feature branch (`git checkout -b feature/amazing-feature`)
3. Commit dine ændringer (`git commit -m 'Add amazing feature'`)
4. Push til branch (`git push origin feature/amazing-feature`)
5. Åbn en Pull Request

## 📝 Licens

Dette projekt er licenseret under MIT License - se [LICENSE](LICENSE) filen for detaljer.

## 🆘 Support

For spørgsmål og support:
- Opret et GitHub Issue
- Kontakt via email: support@mcphub.com
- Se dokumentation: [docs.mcphub.com](https://docs.mcphub.com)

## 🔄 Fordele ved FastAPI + SQLModel

### FastAPI Fordele:
- ✅ **Automatisk API dokumentation** (OpenAPI/Swagger)
- ✅ **Type hints og validering** 
- ✅ **Høj performance** (bygget på Starlette/ASGI)
- ✅ **Moderne async/await support**
- ✅ **Automatisk JSON serialisering**
- ✅ **Indbygget dependency injection**
- ✅ **Bedre testbarhed**

### SQLModel Fordele:
- ✅ **Type safety** med Pydantic integration
- ✅ **Moderne ORM** baseret på SQLAlchemy 2.0+
- ✅ **Bedre IDE support** med autocompletion
- ✅ **Automatisk schema generation**
- ✅ **Mindre boilerplate code**
- ✅ **Seamless API model integration**