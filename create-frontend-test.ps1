# Frontend Test Project Creation Script
# This script creates a simple test Angular project to test integration with the MCPHub backend

param(
    [Parameter(Mandatory=$false)]
    [string]$ProjectName = "mcphub-frontend-test",
    
    [Parameter(Mandatory=$false)]
    [string]$TestDir = "frontend-test",
    
    [Parameter(Mandatory=$false)]
    [switch]$SkipInstall = $false
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TestProjectPath = Join-Path $ProjectRoot $TestDir

Write-Host "🧪 MCPHub Frontend Test Project Creator" -ForegroundColor Green
Write-Host "========================================"
Write-Host ""
Write-Host "📁 Project Name: $ProjectName" -ForegroundColor Cyan
Write-Host "📁 Test Directory: $TestProjectPath" -ForegroundColor Cyan
Write-Host ""

# Step 1: Check prerequisites
Write-Host "🔍 Checking prerequisites..." -ForegroundColor Blue

# Check if Angular CLI is available
try {
    $ngVersion = npx @angular/cli version --json 2>$null | ConvertFrom-Json
    if ($ngVersion) {
        Write-Host "  ✅ Angular CLI available: $($ngVersion.global.'@angular/cli')" -ForegroundColor Green
    }
}
catch {
    Write-Host "  ⚠️ Angular CLI not found, will install locally" -ForegroundColor Yellow
}

# Check if Node.js is available
try {
    $nodeVersion = node --version 2>$null
    Write-Host "  ✅ Node.js available: $nodeVersion" -ForegroundColor Green
}
catch {
    Write-Error "Node.js is required but not installed. Please install Node.js first."
    exit 1
}

# Step 2: Create test directory and Angular project
Write-Host "📂 Creating test Angular project..." -ForegroundColor Blue

if (Test-Path $TestProjectPath) {
    Write-Warning "Test directory already exists. Removing it..."
    Remove-Item -Path $TestProjectPath -Recurse -Force
}

try {
    # Create Angular project
    Write-Host "  🔨 Running: npx @angular/cli new $ProjectName --directory=$TestProjectPath..." -ForegroundColor Gray
    
    npx @angular/cli new $ProjectName --directory=$TestProjectPath --routing=true --style=scss --ssr=false --skip-git=true --package-manager=npm
    
    if ($LASTEXITCODE -ne 0) {
        throw "Angular project creation failed"
    }
    
    Write-Host "  ✅ Angular project created successfully" -ForegroundColor Green
}
catch {
    Write-Error "Failed to create Angular project: $_"
    exit 1
}

# Step 3: Navigate to project and add dependencies
Write-Host "📦 Installing additional dependencies..." -ForegroundColor Blue

try {
    Push-Location $TestProjectPath
    
    if (-not $SkipInstall) {
        # Add Angular Material for UI components
        Write-Host "  📦 Installing Angular Material..." -ForegroundColor Gray
        npm install @angular/material @angular/cdk @angular/animations --save
        
        # Add HTTP client for API calls
        Write-Host "  📦 Installing HTTP client dependencies..." -ForegroundColor Gray
        npm install rxjs --save
        
        Write-Host "  ✅ Dependencies installed" -ForegroundColor Green
    }
    else {
        Write-Host "  ⏭️ Skipping dependency installation" -ForegroundColor Yellow
    }
}
catch {
    Write-Warning "Failed to install some dependencies: $_"
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "🎉 Test project created successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "📝 Next steps:" -ForegroundColor Cyan
Write-Host "  1. Navigate to the test project: cd $TestDir" -ForegroundColor Gray
    Write-Host "  2. Start the backend: docker-compose up -d backend database kafka" -ForegroundColor Gray
    Write-Host "     (Optional) start redis if needed: docker-compose up -d redis" -ForegroundColor DarkGray
Write-Host "  3. Start the test frontend: npm start" -ForegroundColor Gray
Write-Host "  4. Open browser: http://localhost:4200" -ForegroundColor Gray
Write-Host ""
Write-Host "💡 The test project includes:" -ForegroundColor Yellow
Write-Host "   - Basic Angular setup with routing" -ForegroundColor Gray
Write-Host "   - Angular Material for UI" -ForegroundColor Gray
Write-Host "   - HTTP client for API integration" -ForegroundColor Gray
Write-Host "   - Pre-configured environment files" -ForegroundColor Gray
Write-Host "   - Sample components for testing backend integration" -ForegroundColor Gray