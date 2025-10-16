# 🧪 Testing Scripts Overview

## Quick Start Testing

### 1. Start Test Environment
```powershell
# Automatisk start af hele test miljøet
.\start-test-environment.ps1
```

**Dette script**:
- ✅ Starter alle Docker services
- ✅ Venter på at services er klar
- ✅ Tester backend API connectivity
- ✅ Verificerer Kafka KRaft mode (ingen Zookeeper)
- ✅ Viser alle service URLs

### 2. Validate Setup
```powershell
# Hurtig validering af hele setup
.\validate-setup.ps1
```

**Dette script**:
- ✅ Tjekker at alle Docker containers kører
- ✅ Tester backend API health
- ✅ Verificerer official servers registry
- ✅ Tester database connectivity
- ✅ Bekræfter Kafka KRaft mode
- ✅ Tester key API endpoints

## Manual Testing

### Backend API Testing
```powershell
# Test health endpoint
Invoke-RestMethod -Uri "http://localhost:8000/health"

# Test official servers registry
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/registry"

# Test server recommendations
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/recommendations"
```

### Kafka KRaft Testing
```powershell
# List topics (no Zookeeper dependency)
docker exec kafka kafka-topics --bootstrap-server localhost:9092 --list

# Create test topic
docker exec kafka kafka-topics --bootstrap-server localhost:9092 --create --topic mcp-test --partitions 3 --replication-factor 1

# Test broker API
docker exec kafka kafka-broker-api-versions --bootstrap-server localhost:9092
```

### Database Testing
```powershell
# Connect to database
docker exec -it database mysql -u mcphub_user -p mcphub

# Quick query
docker exec database mysql -u mcphub_user -pmcphub_password -e "SELECT COUNT(*) FROM mcphub.mcp_servers;"
```

## OpenMcpUI Integration Setup

### Environment Setup
```powershell
# Set API base URL for OpenMcpUI
$env:REACT_APP_API_BASE_URL = "http://localhost:8000/api/v1"

# Verify environment
echo $env:REACT_APP_API_BASE_URL
```

### Start OpenMcpUI Development
```powershell
# I OpenMcpUI projekt folder
cd c:\path\to\OpenMcpUI

# Install dependencies
npm install

# Start development server  
npm start
```

## Service URLs Reference

| Service | URL | Description |
|---------|-----|-------------|
| Backend API | http://localhost:8000 | FastAPI backend |
| Interactive Docs | http://localhost:8000/docs | Swagger UI |
| Health Check | http://localhost:8000/health | Service health |
| Official Servers | http://localhost:8000/api/v1/official-servers/registry | Server registry |
| Prometheus | http://localhost:9090 | Metrics collection |
| Grafana | http://localhost:3001 | Dashboards (admin/admin) |
| MariaDB | localhost:3306 | Database (mcphub_user/mcphub_password) |
| Redis | localhost:6379 | Cache |
| Kafka | localhost:9092 | Message broker (KRaft mode) |

## Troubleshooting Commands

### Check Services Status
```powershell
# See all running containers
docker-compose ps

# View logs for all services
docker-compose logs -f

# View logs for specific service
docker-compose logs -f backend
docker-compose logs -f kafka
```

### Reset Environment
```powershell
# Stop all services
docker-compose down

# Remove volumes (CAUTION: deletes data)
docker-compose down -v

# Restart everything
docker-compose up -d
```

### Port Conflicts
```powershell
# Check port usage
netstat -an | findstr ":8000"
netstat -an | findstr ":3306"
netstat -an | findstr ":9092"

# Kill process on port (if needed)
# Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess | Stop-Process
```

## Testing Checklist

### Before OpenMcpUI Development
- [ ] All Docker services running (`docker-compose ps`)
- [ ] Backend health check passes (`http://localhost:8000/health`)
- [ ] Official servers registry loads
- [ ] Kafka KRaft working (no Zookeeper)
- [ ] Database accessible
- [ ] Environment variables set

### OpenMcpUI Integration Points
- [ ] API base URL configured
- [ ] CORS working (backend allows localhost:3000)
- [ ] Official servers API responses
- [ ] Server installation endpoints
- [ ] Kafka testing endpoints

### Production Readiness
- [ ] All tests pass in `validate-setup.ps1`
- [ ] No error logs in services
- [ ] Performance acceptable
- [ ] Monitoring working (Prometheus/Grafana)

Det nemmeste er at køre `.\start-test-environment.ps1` og derefter `.\validate-setup.ps1` for at få hele setup testet på få minutter! 🚀