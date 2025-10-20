# Frontend Test Integration Validator
# This script validates that the frontend test project can communicate with the backend

param(
    [Parameter(Mandatory=$false)]
    [string]$TestDir = "frontend-test",
    
    [Parameter(Mandatory=$false)]
    [string]$BackendUrl = "http://localhost:8000"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TestProjectPath = Join-Path $ProjectRoot $TestDir

Write-Host "🔍 MCPHub Frontend-Backend Integration Test" -ForegroundColor Green
Write-Host "============================================"
Write-Host ""

# Step 1: Check if test project exists
Write-Host "1️⃣ Checking test project..." -ForegroundColor Blue

if (-not (Test-Path $TestProjectPath)) {
    Write-Error "Test project not found at: $TestProjectPath"
    Write-Host "Please run: .\create-complete-frontend-test.ps1 first" -ForegroundColor Yellow
    exit 1
}

Write-Host "✅ Test project found" -ForegroundColor Green

# Step 2: Check backend availability
Write-Host ""
Write-Host "2️⃣ Testing backend connectivity..." -ForegroundColor Blue

try {
    Write-Host "🔍 Testing backend health endpoint..." -ForegroundColor Gray
    $healthResponse = Invoke-RestMethod -Uri "$BackendUrl/health" -Method Get -TimeoutSec 10
    Write-Host "✅ Backend is responsive" -ForegroundColor Green
    Write-Host "   Status: $($healthResponse.status)" -ForegroundColor Cyan
}
catch {
    Write-Warning "Backend not available at $BackendUrl"
    Write-Host "❌ Please ensure backend is running:" -ForegroundColor Red
    Write-Host "   docker-compose up -d backend database kafka" -ForegroundColor Gray
    Write-Host "   (Optional) start redis separately with: docker-compose up -d redis" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "💡 You can still create the test project, but API calls won't work until backend is started" -ForegroundColor Yellow
}

# Step 3: Test specific API endpoints
Write-Host ""
Write-Host "3️⃣ Testing API endpoints..." -ForegroundColor Blue

$endpoints = @(
    @{ Name = "Health Check"; Url = "/health"; Description = "Backend health status" }
    @{ Name = "Servers List"; Url = "/api/v1/servers"; Description = "MCP servers list" }
    @{ Name = "Official Servers"; Url = "/api/v1/official-servers/registry"; Description = "Official server registry" }
    @{ Name = "API Documentation"; Url = "/docs"; Description = "FastAPI Swagger UI" }
)

foreach ($endpoint in $endpoints) {
    try {
        Write-Host "🔍 Testing $($endpoint.Name)..." -ForegroundColor Gray
        $response = Invoke-WebRequest -Uri "$BackendUrl$($endpoint.Url)" -Method Get -TimeoutSec 5
        
        if ($response.StatusCode -eq 200) {
            Write-Host "   ✅ $($endpoint.Name): OK ($($response.StatusCode))" -ForegroundColor Green
        } else {
            Write-Host "   ⚠️ $($endpoint.Name): $($response.StatusCode)" -ForegroundColor Yellow
        }
    }
    catch {
        Write-Host "   ❌ $($endpoint.Name): Failed ($($_.Exception.Message))" -ForegroundColor Red
    }
}

# Step 4: Check Docker services
Write-Host ""
Write-Host "4️⃣ Checking Docker services..." -ForegroundColor Blue

try {
    $dockerPs = docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" 2>$null
    
    if ($dockerPs) {
        Write-Host "🐳 Docker services:" -ForegroundColor Cyan
        Write-Host $dockerPs -ForegroundColor Gray
        
        # Check for specific MCPHub services
    # Redis is optional; do not require it by default
    $mcpServices = @("backend", "database", "kafka")
        foreach ($service in $mcpServices) {
            if ($dockerPs -match $service) {
                Write-Host "   ✅ ${service}: Running" -ForegroundColor Green
            } else {
                Write-Host "   ❌ ${service}: Not running" -ForegroundColor Red
            }
        }
    } else {
        Write-Host "❌ Docker not available or no containers running" -ForegroundColor Red
    }
}
catch {
    Write-Host "❌ Could not check Docker status: $($_.Exception.Message)" -ForegroundColor Red
}

# Step 5: Test frontend project structure
Write-Host ""
Write-Host "5️⃣ Validating test project structure..." -ForegroundColor Blue

try {
    Push-Location $TestProjectPath
    
    $requiredFiles = @(
        "proxy.conf.json",
        "src/environments/environment.ts", 
        "src/environments/environment.prod.ts",
        "angular.json",
        "package.json"
    )
    
    foreach ($file in $requiredFiles) {
        if (Test-Path $file) {
            Write-Host "   ✅ $file" -ForegroundColor Green
        } else {
            Write-Host "   ❌ $file (missing)" -ForegroundColor Red
        }
    }
    
    # Check proxy configuration
    if (Test-Path "proxy.conf.json") {
        $proxyConfig = Get-Content "proxy.conf.json" -Raw | ConvertFrom-Json
        if ($proxyConfig."/api/*".target) {
            Write-Host "   ✅ Proxy configured for: $($proxyConfig."/api/*".target)" -ForegroundColor Green
        }
    }
    
    # Check if dependencies are installed
    if (Test-Path "node_modules") {
        Write-Host "   ✅ Node modules installed" -ForegroundColor Green
    } else {
        Write-Host "   ⚠️ Node modules not installed (run: npm install)" -ForegroundColor Yellow
    }
}
catch {
    Write-Host "❌ Could not validate project structure: $($_.Exception.Message)" -ForegroundColor Red
}
finally {
    Pop-Location
}

# Step 6: Provide recommendations
Write-Host ""
Write-Host "🎯 Integration Test Summary" -ForegroundColor Green
Write-Host "===========================" 
Write-Host ""

$backendRunning = $false
try {
    Invoke-RestMethod -Uri "$BackendUrl/health" -Method Get -TimeoutSec 5 | Out-Null
    $backendRunning = $true
}
catch { }

if ($backendRunning) {
    Write-Host "✅ Backend is running and accessible" -ForegroundColor Green
    Write-Host "✅ Test project is configured" -ForegroundColor Green
    Write-Host ""
    Write-Host "🚀 You can now start the frontend test:" -ForegroundColor Cyan
    Write-Host "   cd $TestDir" -ForegroundColor Gray
    Write-Host "   npm start" -ForegroundColor Gray
    Write-Host ""
    Write-Host "🌐 Then open: http://localhost:4200" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "🧪 Test API integration in browser console:" -ForegroundColor Yellow
    Write-Host "   fetch('/api/v1/health').then(r => r.json()).then(console.log)" -ForegroundColor Gray
} else {
    Write-Host "❌ Backend is not running" -ForegroundColor Red
    Write-Host ""
    Write-Host "📝 To start the backend:" -ForegroundColor Yellow
    Write-Host "   docker-compose up -d backend database kafka" -ForegroundColor Gray
    Write-Host "   (Optional) start redis separately with: docker-compose up -d redis" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "⏳ Wait for services to be ready, then start frontend:" -ForegroundColor Yellow
    Write-Host "   cd $TestDir" -ForegroundColor Gray
    Write-Host "   npm start" -ForegroundColor Gray
}

Write-Host ""
Write-Host "📚 Additional resources:" -ForegroundColor Cyan
Write-Host "   - Backend API docs: $BackendUrl/docs" -ForegroundColor Gray
Write-Host "   - Test project README: $TestDir/README.md" -ForegroundColor Gray
Write-Host "   - Migration guide: ANGULAR_MIGRATION_GUIDE.md" -ForegroundColor Gray