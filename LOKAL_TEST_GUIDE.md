# 🧪 Lokal Test Guide - OpenMcpHub (inkl. indbygget UI)

## 🚀 Hurtig Start (5 minutter)

### 1. Start Backend (OpenMcpHub)
```powershell
# Fra projekt roden
cd c:\projects\OpenMcpHub

# Start alle services med Docker Compose
docker-compose up -d

# Tjek at alt kører
docker-compose ps
```

**Forventede services**:
- ✅ `database` (MariaDB på port 3306)
- ✅ `redis` (optional — Redis på port 6379)
- ✅ `kafka` (KRaft mode på port 9092)
- ✅ `backend` (FastAPI på port 8000)
- ✅ `prometheus` (Metrics på port 9090)
- ✅ `grafana` (Dashboards på port 3001)

### 2. Test Backend API
```powershell
# Test health endpoint
Invoke-RestMethod -Uri "http://localhost:8000/health"

# Test official servers registry
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/registry"

# Test Kafka KRaft (ingen Zookeeper!)
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/servers" -Method Get
```

### 3. Frontend (indbygget Angular UI)
Frontend er integreret i dette repo under `frontend/` og kører via Docker Compose.

```powershell
# Ingen ekstra trin – UI startes af docker-compose
docker-compose ps
# Forvent container 'frontend' som lytter på port 4200
```

**Frontend tilgængelig på**: http://localhost:4200

## 🔧 Detaljeret Test Scenarios

### Backend API Tests

#### 1. Official Servers API
```powershell
# Get all official servers
$response = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/registry"
$response.official_servers

# Get Confluent Kafka server details
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/server/confluent-kafka/config"

# Check server availability
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/server/confluent-kafka/status"

# Sync official servers to database
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/sync" -Method Post
```

#### 2. Kafka KRaft Testing
```powershell
# Test Kafka connection (no Zookeeper dependency)
$kafkaConfig = @{
    bootstrap_servers = "localhost:9092"
    security_protocol = "PLAINTEXT"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/v1/kafka/test-connection" -Method Post -Body $kafkaConfig -ContentType "application/json"

# Create test topic
$topicConfig = @{
    name = "mcp-test-topic"
    partitions = 3
    replication_factor = 1
    config = @{
        "cleanup.policy" = "delete"
        "retention.ms" = "86400000"
    }
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/v1/kafka/topics" -Method Post -Body $topicConfig -ContentType "application/json"
```

#### 3. MCP Server Management
```powershell
# List all MCP servers
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/servers"

# Create new custom server
$serverConfig = @{
    name = "Test File Server"
    server_type = "filesystem"
    description = "Test file system server"
    configuration = @{
        base_path = "/tmp/test"
        readonly = $false
    }
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/v1/servers" -Method Post -Body $serverConfig -ContentType "application/json"
```

### Frontend UI Tests

#### 1. Official Servers Page
**URL**: http://localhost:3000/official-servers

**Test scenarios**:
- ✅ Browse server categories (messaging, database, knowledge)
- ✅ View Confluent Kafka server details
- ✅ Click "Install" button (should show wizard)
- ✅ Filter servers by category
- ✅ Search for specific servers

#### 2. Server Installation Wizard
**Trigger**: Click "Install" på official server

**Test scenarios**:
- ✅ Prerequisites check display
- ✅ Configuration form (environment variables)
- ✅ Installation progress indication
- ✅ Error handling og recovery
- ✅ Success confirmation

#### 3. Kafka Testing Interface
**URL**: http://localhost:3000/kafka-test

**Test scenarios**:
- ✅ Connection test (KRaft mode, no Zookeeper)
- ✅ Topic creation/deletion
- ✅ Send test message
- ✅ Consume messages
- ✅ Health monitoring display

## 🐛 Troubleshooting Guide

### Common Issues & Solutions

#### Backend Issues

**1. Port Conflicts**:
```powershell
# Check hvilke porte er i brug
netstat -an | findstr ":8000"
netstat -an | findstr ":3306"
netstat -an | findstr ":9092"

# Stop conflicting services
docker-compose down
```

**2. Database Connection**:
```powershell
# Test database direkte
docker exec -it database mysql -u mcphub_user -p mcphub

# Check database logs
docker-compose logs database
```

**3. Kafka KRaft Issues**:
```powershell
# Check Kafka logs (ingen Zookeeper logs!)
docker-compose logs kafka

# Test Kafka direkte
docker exec -it kafka kafka-topics --bootstrap-server localhost:9092 --list
```

#### Frontend Issues

**1. API Connection**:
```javascript
// Test i browser console
fetch('http://localhost:8000/health')
  .then(r => r.json())
  .then(console.log)
```

**2. CORS Issues**:
Backend er allerede konfigureret til at acceptere requests fra `http://localhost:3000`

**3. Environment Variables**:
```powershell
# Verificer environment variables
echo $env:REACT_APP_API_BASE_URL
```

### Logs & Debugging

#### Backend Logs
```powershell
# All services logs
docker-compose logs -f

# Specific service logs
docker-compose logs -f backend
docker-compose logs -f kafka
docker-compose logs -f database
```

#### Database Inspection
```powershell
# Connect til database
docker exec -it database mysql -u mcphub_user -p mcphub

# Show tables
SHOW TABLES;
SELECT * FROM mcp_servers;
```

#### Kafka Inspection
```powershell
# List topics (KRaft mode)
docker exec -it kafka kafka-topics --bootstrap-server localhost:9092 --list

# Describe cluster (no Zookeeper!)
docker exec -it kafka kafka-broker-api-versions --bootstrap-server localhost:9092
```

## 📊 Monitoring & Metrics

### Prometheus Metrics
**URL**: http://localhost:9090

**Nyttige queries**:
- `http_requests_total` - HTTP request count
- `kafka_server_* ` - Kafka metrics
- `mcp_servers_active` - Active MCP servers

### Grafana Dashboards  
**URL**: http://localhost:3001
**Login**: admin/admin

**Dashboards**:
- System Overview
- Kafka Monitoring
- MCP Server Status

## 🧪 Test Checklist

### Backend API ✅
- [ ] Health endpoint responds
- [ ] Official servers registry loads
- [ ] Kafka KRaft connection works (no Zookeeper)
- [ ] MCP server CRUD operations
- [ ] Database connectivity
- [ ] Redis caching (optional)
- [ ] Metrics collection

### Frontend UI ✅
- [ ] Official servers page loads
- [ ] Server categories display
- [ ] Installation wizard works
- [ ] Kafka test interface functional
- [ ] Search and filtering
- [ ] Error handling graceful
- [ ] Real-time updates

### Integration ✅
- [ ] Frontend → Backend API communication
- [ ] Official server installation flow
- [ ] Kafka KRaft testing end-to-end
- [ ] Error recovery workflows
- [ ] Performance acceptable

## 🚀 Quick Validation Commands

### One-liner Backend Test
```powershell
curl http://localhost:8000/health && curl http://localhost:8000/api/v1/official-servers/registry
```

### One-liner Kafka KRaft Test
```powershell
docker exec kafka kafka-topics --bootstrap-server localhost:9092 --list
```

### One-liner Database Test
```powershell
docker exec database mysql -u mcphub_user -pmcphub_password -e "SELECT COUNT(*) FROM mcphub.mcp_servers;"
```

## 📱 Mobile/Responsive Testing

OpenMcpUI skal også testes på forskellige skærmstørrelser:
- 📱 Mobile (375px)
- 📟 Tablet (768px)  
- 💻 Desktop (1024px+)

## ⚡ Performance Testing

### Load Testing med K6
```javascript
// kafka-load-test.js
import http from 'k6/http';

export default function() {
  // Test Kafka API endpoints
  http.get('http://localhost:8000/api/v1/kafka/topics');
}
```

```powershell
k6 run kafka-load-test.js
```

Den nemmeste test-tilgang er at bruge **Docker Compose** til backend og **npm start** til frontend. Alt er allerede konfigureret til at fungere sammen lokalt! 🎉