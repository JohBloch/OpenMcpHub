# Quick Start Guide: Migrering af Angular OpenMcpUI

## 🎯 Hvad skal der til for at flytte din Angular OpenMcpUI til dette projekt?

### 📋 Forudsætninger
- Din eksisterende Angular OpenMcpUI kodebase
- Node.js 18+ installeret
- Angular CLI installeret (`npm install -g @angular/cli`)
- Docker Desktop installeret (til test)

### 🚀 Trin-for-Trin Migration

#### 1️⃣ **Forberedelse (5 minutter)**
```powershell
# Naviger til dit OpenMcpHub projekt
cd c:\projects\OpenMcpHub

# Sikre dig at alt er opdateret
git pull
```

#### 2️⃣ **Automatisk Migration (2 minutter)**
```powershell
# Brug den automatiske migrationsscript
.\migrate-angular.ps1 -SourcePath "c:\sti\til\din\OpenMcpUI" -Backup -Setup

# Eksempel:
.\migrate-angular.ps1 -SourcePath "c:\projects\MyOpenMcpUI" -Backup -Setup
```

**Dette script gør automatisk:**
- ✅ Opretter backup af eksisterende frontend (hvis den findes)
- ✅ Kopierer hele din Angular projekt til `frontend/` mappen
- ✅ Opretter `proxy.conf.json` til lokal udvikling
- ✅ Opdaterer `environment.ts` og `environment.prod.ts`
- ✅ Opretter `Dockerfile` til containerisering
- ✅ Installerer npm dependencies
- ✅ Opdaterer `angular.json` med proxy konfiguration

#### 3️⃣ **Tilpas API Services (15-30 minutter)**

**A. Opret nye TypeScript modeller:**
```typescript
// frontend/src/app/models/mcp-server.model.ts - ALLEREDE OPRETTET I GUIDEN
// frontend/src/app/models/official-server.model.ts - ALLEREDE OPRETTET I GUIDEN
```

**B. Opdater dine eksisterende services:**
- Se `ANGULAR_CODE_ADAPTATION.md` for detaljeret guide
- Hovedændringer: API base URL, nye endpoints, fejlhåndtering

**C. Nye services til Official MCP Servers:**
```typescript
// frontend/src/app/services/official-server.service.ts - NY FUNKTIONALITET
```

#### 4️⃣ **Test Integration (10 minutter)**
```powershell
# Start backend services
docker-compose up -d backend database kafka
# (Optional) Start Redis separately if you enabled optional caching: docker-compose up -d redis

# Test Angular frontend separat
cd frontend
ng serve

# Åbn browser: http://localhost:4200
# Backend API: http://localhost:8000/api/v1 (skal virke gennem proxy)
```

#### 5️⃣ **Full Stack Test (5 minutter)**
```powershell
# Start alt sammen
docker-compose up -d

# Test services:
# Frontend: http://localhost:4200
# Backend: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### 🎨 Hvad får du ud af migrationen?

#### **Nye Funktioner til din Angular frontend:**
1. **Official MCP Server Browser** 🌟
   - Confluent Kafka MCP Server
   - Microsoft OneDrive, SharePoint, Teams
   - Atlassian Confluence, Jira
   - 20+ andre officielle servere

2. **Modern Backend Integration** ⚡
   - FastAPI med automatisk OpenAPI documentation
   - Type-safe SQLModel integration
   - Async performance forbedringer

3. **Enhanced Server Management** 🔧
   - Start/stop/restart functionality
   - Real-time server health monitoring
   - Connection tracking
   - Configuration wizards

4. **Kafka Integration** 📡
   - KRaft mode (ingen Zookeeper)
   - Producer/consumer interfaces
   - Topic management
   - Message streaming visualization

#### **Development Benefits:**
- ✅ **Hot Reload**: Både frontend og backend
- ✅ **Proxy Setup**: Automatisk API routing
- ✅ **Docker Integration**: Konsistent miljø
- ✅ **TypeScript Support**: Type-safe API integration
- ✅ **Azure Ready**: `azd up` deployment

### 🛠️ Manual Steps (hvis automatisk migration ikke virker)

#### **Plan B: Manual kopiering**
```powershell
# Opret frontend mappe
New-Item -ItemType Directory -Path "frontend" -Force

# Kopier dit Angular projekt
Copy-Item -Path "c:\sti\til\din\OpenMcpUI\*" -Destination "frontend\" -Recurse -Force

# Følg ANGULAR_MIGRATION_GUIDE.md for manuel setup
```

### 🔧 Hvad skal opdateres i din eksisterende kode?

#### **API Endpoints (automatisk med proxy)**
```typescript
// FØR: http://localhost:3000/api/servers
// EFTER: http://localhost:8000/api/v1/servers (gennem proxy)

// Din eksisterende Angular kode vil fungere med proxy!
```

#### **Nye Angular Components du kan tilføje:**
1. `OfficialServerBrowserComponent` - Browse officielle servere
2. `ServerInstallationWizardComponent` - Installation guide
3. `KafkaManagerComponent` - Kafka topic management
4. `ServerHealthMonitorComponent` - Real-time monitoring

#### **Environment Configuration (automatisk opdateret)**
```typescript
// frontend/src/environments/environment.ts
export const environment = {
  production: false,
  apiBaseUrl: 'http://localhost:8000/api/v1',  // Automatisk sat
  version: '2.0.0'
};
```

### 🧪 Test Checklist

Efter migration, test disse funktioner:

#### **Basic Functionality:**
- [ ] `ng serve` starter uden fejl
- [ ] Kan browse til http://localhost:4200
- [ ] API kald fungerer gennem proxy
- [ ] Eksisterende komponenter loader korrekt

#### **New Features:**
- [ ] Kan se officielle MCP servere (`/api/v1/official-servers/registry`)
- [ ] Server start/stop fungerer
- [ ] Kafka connection virker
- [ ] Health checks rapporterer status

#### **Docker Integration:**
- [ ] `docker-compose up -d` starter alt
- [ ] Frontend container bygger korrekt
- [ ] API routing fungerer i container

### 🚀 Deployment Test

```powershell
# Test Azure deployment pipeline
azd auth login
azd init
azd up

# Dette vil:
# 1. Provisioner Azure ressourcer med Terraform
# 2. Bygge Angular app til produktion
# 3. Deploy både frontend og backend
# 4. Setup Kafka, database, Key Vault
```

### 💡 Pro Tips

1. **Keep Your Existing Code:** Migrationsscriptet bevarer al din kode
2. **Gradual Migration:** Du kan migrere service for service
3. **Proxy Development:** Lokal udvikling bruger proxy til seamless integration
4. **Docker Benefits:** Konsistent miljø på tværs af team
5. **Azure Integration:** Én kommando deployment med `azd up`

### 🆘 Troubleshooting

#### **Hvis Angular serve fejler:**
```powershell
cd frontend
npm install
ng serve --disable-host-check
```

#### **Hvis proxy ikke virker:**
- Tjek `proxy.conf.json` findes
- Verificer `angular.json` har `proxyConfig` sat
- Sørg for backend kører på port 8000

#### **Hvis Docker build fejler:**
```powershell
# Bygge separat for debugging
docker build -t mcphub-frontend ./frontend
docker run -p 4200:4200 mcphub-frontend
```

### 📞 Support

Se disse filer for detaljeret hjælp:
- `ANGULAR_MIGRATION_GUIDE.md` - Komplet migrationsguide
- `ANGULAR_CODE_ADAPTATION.md` - Kode tilpasning
- `TESTING_README.md` - Test instruktioner
- `start-test-environment.ps1` - Automatisk test setup

**Din Angular OpenMcpUI bliver en integreret del af et moderne, skalerbart MCP management platform! 🎉**