# Quick Start Test Script for OpenMcpHub (inkl. integreret UI)
# Run this script to quickly test the entire setup

Write-Host "🚀 Starting OpenMcpHub Test Environment..." -ForegroundColor Green

# Function to test if a port is available
function Test-Port {
    param([int]$Port)
    try {
        $connection = New-Object System.Net.Sockets.TcpClient("localhost", $Port)
        $connection.Close()
        return $true
    }
    catch {
        return $false
    }
}

# Function to wait for service
function Wait-ForService {
    param([string]$Name, [int]$Port, [int]$TimeoutSeconds = 60)
    
    Write-Host "⏳ Waiting for $Name on port $Port..." -ForegroundColor Yellow
    $elapsed = 0
    
    while ($elapsed -lt $TimeoutSeconds) {
        if (Test-Port -Port $Port) {
            Write-Host "✅ $Name is ready!" -ForegroundColor Green
            return $true
        }
        Start-Sleep -Seconds 2
        $elapsed += 2
    }
    
    Write-Host "❌ $Name failed to start within $TimeoutSeconds seconds" -ForegroundColor Red
    return $false
}

# Check if Docker is running
try {
    docker version | Out-Null
    Write-Host "✅ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker is not running. Please start Docker Desktop first." -ForegroundColor Red
    exit 1
}

# Start backend services
Write-Host "🐳 Starting Docker Compose services..." -ForegroundColor Cyan
docker compose up -d

# Wait for services to be ready
$services = @{
    "MariaDB Database" = 3306
    # Redis (optional) is mapped to host port 6380 (container port 6379) when used
    # If you do not need Redis for caching or optional features you can skip starting it.
    "Redis Cache" = 6380
    "Kafka KRaft" = 9092
    "FastAPI Backend" = 8000
    "Prometheus" = 9090
    "Grafana" = 3001
}

$allReady = $true
foreach ($service in $services.GetEnumerator()) {
    if (-not (Wait-ForService -Name $service.Key -Port $service.Value)) {
        $allReady = $false
    }
}

if (-not $allReady) {
    Write-Host "❌ Some services failed to start. Check logs with: docker compose logs" -ForegroundColor Red
    exit 1
}

# Test backend API endpoints
Write-Host "🧪 Testing Backend API..." -ForegroundColor Cyan

try {
    # Test health endpoint
    $health = Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 10
    if ($health.status -eq "ok") {
        Write-Host "✅ Health check passed" -ForegroundColor Green
    } else {
        Write-Host "⚠️ Health check shows: $($health.status)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "❌ Health check failed: $($_.Exception.Message)" -ForegroundColor Red
}

try {
    # Test official servers registry
    $registry = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/registry" -TimeoutSec 10
    $serverCount = 0
    if ($registry.official_servers) { $serverCount = $registry.official_servers.PSObject.Properties.Count }
    if ($registry.community_servers) { $serverCount += $registry.community_servers.PSObject.Properties.Count }
    Write-Host "✅ Official servers registry loaded ($serverCount servers)" -ForegroundColor Green
} catch {
    Write-Host "❌ Official servers registry failed: $($_.Exception.Message)" -ForegroundColor Red
}

try {
    # Test Kafka KRaft (no Zookeeper)
    $kafkaResult = docker exec kafka kafka-broker-api-versions --bootstrap-server localhost:9092 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Kafka KRaft mode is working (no Zookeeper needed!)" -ForegroundColor Green
    } else {
        Write-Host "❌ Kafka KRaft connection failed" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Kafka test failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Display service URLs
Write-Host "`n🌐 Service URLs:" -ForegroundColor Cyan
Write-Host "• Backend API: http://localhost:8000" -ForegroundColor White
Write-Host "• API Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host "• Health Check: http://localhost:8000/health" -ForegroundColor White
Write-Host "• Official Servers: http://localhost:8000/api/v1/official-servers/registry" -ForegroundColor White
Write-Host "• Prometheus: http://localhost:9090" -ForegroundColor White
Write-Host "• Grafana: http://localhost:3001 (admin/admin)" -ForegroundColor White

Write-Host "`n📝 UI (Angular) is integrated and served via Docker Compose:" -ForegroundColor Cyan
Write-Host "• Open: http://localhost:4200" -ForegroundColor White

Write-Host "`n🧪 Test Commands:" -ForegroundColor Cyan
Write-Host "# Test official servers" -ForegroundColor Gray
Write-Host "Invoke-RestMethod -Uri 'http://localhost:8000/api/v1/official-servers/registry'" -ForegroundColor Gray
Write-Host "`n# Test Kafka topics" -ForegroundColor Gray
Write-Host "docker exec kafka kafka-topics --bootstrap-server localhost:9092 --list" -ForegroundColor Gray
Write-Host "`n# View logs" -ForegroundColor Gray
Write-Host "docker compose logs -f backend" -ForegroundColor Gray

Write-Host "`n🎉 OpenMcpHub test environment is ready!" -ForegroundColor Green
Write-Host "📖 See LOKAL_TEST_GUIDE.md for detailed testing scenarios" -ForegroundColor Cyan