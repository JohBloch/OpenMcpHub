# Validate OpenMcpHub Setup
# Quick validation script to ensure everything is working

Write-Host "🔍 Validating OpenMcpHub Setup..." -ForegroundColor Cyan

$tests = @()

# Test 1: Docker Services Running
Write-Host "`n1️⃣ Testing Docker Services..." -ForegroundColor Yellow
try {
    $containers = docker ps --format "table {{.Names}}\t{{.Status}}" | Select-String "Up"
    $expectedServices = @("database", "redis", "kafka", "backend", "prometheus", "grafana")
    $runningServices = @()
    
    foreach ($line in $containers) {
        foreach ($service in $expectedServices) {
            if ($line -match $service) {
                $runningServices += $service
            }
        }
    }
    
    $missingServices = $expectedServices | Where-Object { $_ -notin $runningServices }
    
    if ($missingServices.Count -eq 0) {
        Write-Host "✅ All Docker services are running" -ForegroundColor Green
        $tests += @{ Name = "Docker Services"; Status = "PASS" }
    } else {
        Write-Host "❌ Missing services: $($missingServices -join ', ')" -ForegroundColor Red
        $tests += @{ Name = "Docker Services"; Status = "FAIL"; Error = "Missing: $($missingServices -join ', ')" }
    }
} catch {
    Write-Host "❌ Docker validation failed: $($_.Exception.Message)" -ForegroundColor Red
    $tests += @{ Name = "Docker Services"; Status = "FAIL"; Error = $_.Exception.Message }
}

# Test 2: Backend API Health
Write-Host "`n2️⃣ Testing Backend API Health..." -ForegroundColor Yellow
try {
    $health = Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 5
    if ($health.status -eq "healthy") {
        Write-Host "✅ Backend API is healthy" -ForegroundColor Green
        $tests += @{ Name = "Backend Health"; Status = "PASS" }
    } else {
        Write-Host "⚠️ Backend API status: $($health.status)" -ForegroundColor Yellow
        $tests += @{ Name = "Backend Health"; Status = "WARN"; Error = "Status: $($health.status)" }
    }
} catch {
    Write-Host "❌ Backend API health check failed" -ForegroundColor Red
    $tests += @{ Name = "Backend Health"; Status = "FAIL"; Error = $_.Exception.Message }
}

# Test 3: Official Servers Registry
Write-Host "`n3️⃣ Testing Official Servers Registry..." -ForegroundColor Yellow
try {
    $registry = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/official-servers/registry" -TimeoutSec 5
    $serverCount = 0
    if ($registry.official_servers) {
        $serverCount = $registry.official_servers.PSObject.Properties.Count
    }
    
    if ($serverCount -gt 0) {
        Write-Host "✅ Official servers registry loaded ($serverCount servers)" -ForegroundColor Green
        $tests += @{ Name = "Official Servers"; Status = "PASS"; Info = "$serverCount servers" }
        
        # List discovered servers
        Write-Host "   Discovered servers:" -ForegroundColor Gray
        $registry.official_servers.PSObject.Properties | ForEach-Object {
            Write-Host "   - $($_.Name): $($_.Value.name)" -ForegroundColor Gray
        }
    } else {
        Write-Host "⚠️ No official servers found in registry" -ForegroundColor Yellow
        $tests += @{ Name = "Official Servers"; Status = "WARN"; Error = "No servers found" }
    }
} catch {
    Write-Host "❌ Official servers registry failed" -ForegroundColor Red
    $tests += @{ Name = "Official Servers"; Status = "FAIL"; Error = $_.Exception.Message }
}

# Test 4: Database Connection
Write-Host "`n4️⃣ Testing Database Connection..." -ForegroundColor Yellow
try {
    $dbTest = docker exec database mysql -u mcphub_user -pmcphub_password -e "SELECT 1 as test;" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Database connection successful" -ForegroundColor Green
        $tests += @{ Name = "Database"; Status = "PASS" }
    } else {
        Write-Host "❌ Database connection failed" -ForegroundColor Red
        $tests += @{ Name = "Database"; Status = "FAIL"; Error = "Connection failed" }
    }
} catch {
    Write-Host "❌ Database test failed: $($_.Exception.Message)" -ForegroundColor Red
    $tests += @{ Name = "Database"; Status = "FAIL"; Error = $_.Exception.Message }
}

# Test 5: Kafka KRaft Mode
Write-Host "`n5️⃣ Testing Kafka KRaft Mode (no Zookeeper)..." -ForegroundColor Yellow
try {
    # Test Kafka broker API
    $kafkaTest = docker exec kafka kafka-broker-api-versions --bootstrap-server localhost:9092 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Kafka KRaft mode is working" -ForegroundColor Green
        $tests += @{ Name = "Kafka KRaft"; Status = "PASS" }
        
        # Check if Zookeeper is NOT running (should not be)
        $zookeeperCheck = docker ps --filter "name=zookeeper" --format "{{.Names}}"
        if ([string]::IsNullOrEmpty($zookeeperCheck)) {
            Write-Host "✅ Confirmed: No Zookeeper dependency (modern KRaft mode)" -ForegroundColor Green
        } else {
            Write-Host "⚠️ Zookeeper container found (unexpected in KRaft mode)" -ForegroundColor Yellow
        }
    } else {
        Write-Host "❌ Kafka KRaft connection failed" -ForegroundColor Red
        $tests += @{ Name = "Kafka KRaft"; Status = "FAIL"; Error = "Connection failed" }
    }
} catch {
    Write-Host "❌ Kafka KRaft test failed: $($_.Exception.Message)" -ForegroundColor Red
    $tests += @{ Name = "Kafka KRaft"; Status = "FAIL"; Error = $_.Exception.Message }
}

# Test 6: API Endpoints Availability
Write-Host "`n6️⃣ Testing Key API Endpoints..." -ForegroundColor Yellow
$endpoints = @{
    "API Docs" = "http://localhost:8000/docs"
    "Server List" = "http://localhost:8000/api/v1/servers"
    "Categories" = "http://localhost:8000/api/v1/official-servers/categories"
}

$apiTests = 0
$apiPassed = 0

foreach ($endpoint in $endpoints.GetEnumerator()) {
    $apiTests++
    try {
        $response = Invoke-WebRequest -Uri $endpoint.Value -TimeoutSec 3 -UseBasicParsing
        if ($response.StatusCode -eq 200) {
            Write-Host "   ✅ $($endpoint.Key): OK" -ForegroundColor Green
            $apiPassed++
        } else {
            Write-Host "   ❌ $($endpoint.Key): HTTP $($response.StatusCode)" -ForegroundColor Red
        }
    } catch {
        Write-Host "   ❌ $($endpoint.Key): Failed" -ForegroundColor Red
    }
}

if ($apiPassed -eq $apiTests) {
    $tests += @{ Name = "API Endpoints"; Status = "PASS"; Info = "$apiPassed/$apiTests endpoints" }
} else {
    $tests += @{ Name = "API Endpoints"; Status = "FAIL"; Error = "$apiPassed/$apiTests endpoints working" }
}

# Summary
Write-Host "`n📋 Test Summary:" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan

$passed = ($tests | Where-Object { $_.Status -eq "PASS" }).Count
$warned = ($tests | Where-Object { $_.Status -eq "WARN" }).Count
$failed = ($tests | Where-Object { $_.Status -eq "FAIL" }).Count

foreach ($test in $tests) {
    $status = switch ($test.Status) {
        "PASS" { "✅ PASS" }
        "WARN" { "⚠️ WARN" }
        "FAIL" { "❌ FAIL" }
    }
    
    $info = ""
    if ($test.Info) { $info = " ($($test.Info))" }
    if ($test.Error) { $info = " - $($test.Error)" }
    
    Write-Host "$status $($test.Name)$info" -ForegroundColor $(if ($test.Status -eq "PASS") { "Green" } elseif ($test.Status -eq "WARN") { "Yellow" } else { "Red" })
}

Write-Host "`nResults: $passed passed, $warned warnings, $failed failed" -ForegroundColor Cyan

if ($failed -eq 0) {
    Write-Host "`n🎉 OpenMcpHub and the integrated UI are ready!" -ForegroundColor Green
    Write-Host "`n🔗 Ready URLs:" -ForegroundColor Cyan
    Write-Host "• Backend API: http://localhost:8000" -ForegroundColor White
    Write-Host "• Interactive API Docs: http://localhost:8000/docs" -ForegroundColor White
    Write-Host "• Official Servers Registry: http://localhost:8000/api/v1/official-servers/registry" -ForegroundColor White
    
    Write-Host "`n📱 UI (Angular) is available at:" -ForegroundColor Cyan
    Write-Host "http://localhost:4200" -ForegroundColor Yellow
} else {
    Write-Host "`n⚠️ Please fix the failed tests before proceeding" -ForegroundColor Red
    Write-Host "Check logs with: docker-compose logs -f" -ForegroundColor Yellow
}