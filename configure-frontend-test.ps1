# Frontend Test Project Configuration Script
# This script configures the test Angular project with MCPHub integration

param(
    [Parameter(Mandatory=$false)]
    [string]$TestDir = "frontend-test"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TestProjectPath = Join-Path $ProjectRoot $TestDir

Write-Host "⚙️ Configuring MCPHub Frontend Test Project" -ForegroundColor Green
Write-Host "============================================"
Write-Host ""

if (-not (Test-Path $TestProjectPath)) {
    Write-Error "Test project directory not found: $TestProjectPath"
    Write-Host "Please run create-frontend-test.ps1 first"
    exit 1
}

Write-Host "📁 Configuring project at: $TestProjectPath" -ForegroundColor Cyan
Write-Host ""

try {
    Push-Location $TestProjectPath

    # Step 1: Create proxy configuration
    Write-Host "🔧 Creating proxy configuration..." -ForegroundColor Blue
    
    $proxyConfig = @{
        "/api/*" = @{
            target = "http://localhost:8000"
            secure = $true
            changeOrigin = $true
            logLevel = "debug"
        }
    }
    
    $proxyConfigJson = $proxyConfig | ConvertTo-Json -Depth 3
    Set-Content -Path "proxy.conf.json" -Value $proxyConfigJson -Encoding UTF8
    Write-Host "  ✅ Created proxy.conf.json" -ForegroundColor Green

    # Step 2: Update environment files
    Write-Host "🌍 Updating environment configuration..." -ForegroundColor Blue
    
    # Development environment
    $devEnvironment = @"
export const environment = {
  production: false,
  apiUrl: 'http://localhost:8000/api/v1',
  version: '1.0.0-test'
};
"@
    Set-Content -Path "src/environments/environment.ts" -Value $devEnvironment -Encoding UTF8
    Write-Host "  ✅ Updated environment.ts" -ForegroundColor Green
    
    # Production environment  
    $prodEnvironment = @"
export const environment = {
  production: true,
  apiUrl: '/api/v1',
  version: '1.0.0-test'
};
"@
    Set-Content -Path "src/environments/environment.prod.ts" -Value $prodEnvironment -Encoding UTF8
    Write-Host "  ✅ Updated environment.prod.ts" -ForegroundColor Green

    # Step 3: Update angular.json for proxy
    Write-Host "📋 Updating Angular configuration..." -ForegroundColor Blue
    
    $angularJsonPath = "angular.json"
    if (Test-Path $angularJsonPath) {
        $angularJson = Get-Content -Path $angularJsonPath -Raw | ConvertFrom-Json
        
        # Get the project name (should be first project)
        $projectName = ($angularJson.projects | Get-Member -MemberType NoteProperty | Select-Object -First 1).Name
        
        # Add proxy configuration to development serve configuration
        if ($angularJson.projects.$projectName.architect.serve.configurations) {
            if (-not $angularJson.projects.$projectName.architect.serve.configurations.development) {
                $angularJson.projects.$projectName.architect.serve.configurations | Add-Member -MemberType NoteProperty -Name "development" -Value @{}
            }
            
            $angularJson.projects.$projectName.architect.serve.configurations.development | Add-Member -MemberType NoteProperty -Name "proxyConfig" -Value "proxy.conf.json" -Force
        }
        
        $angularJson | ConvertTo-Json -Depth 20 | Set-Content -Path $angularJsonPath -Encoding UTF8
        Write-Host "  ✅ Updated angular.json with proxy configuration" -ForegroundColor Green
    }

    Write-Host "✅ Configuration completed successfully!" -ForegroundColor Green
}
catch {
    Write-Error "Configuration failed: $_"
    exit 1
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "🚀 Test project is ready!" -ForegroundColor Green
Write-Host ""
Write-Host "📝 To start testing:" -ForegroundColor Cyan
Write-Host "  1. Start backend services:" -ForegroundColor Gray
    Write-Host "     docker-compose up -d backend database kafka" -ForegroundColor Gray
    Write-Host "     (Optional) start redis separately: docker-compose up -d redis" -ForegroundColor DarkGray
Write-Host ""
Write-Host "  2. Start test frontend:" -ForegroundColor Gray
Write-Host "     cd $TestDir" -ForegroundColor Gray
Write-Host "     ng serve" -ForegroundColor Gray
Write-Host ""
Write-Host "  3. Open browser: http://localhost:4200" -ForegroundColor Gray
Write-Host ""
Write-Host "💡 The proxy will automatically forward /api/* calls to http://localhost:8000" -ForegroundColor Yellow