# MCPHub Test Components Generator
# This script generates test components for the Angular test project

param(
    [Parameter(Mandatory=$false)]
    [string]$TestDir = "frontend-test"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TestProjectPath = Join-Path $ProjectRoot $TestDir

Write-Host "🧩 Generating MCPHub Test Components" -ForegroundColor Green
Write-Host "===================================="
Write-Host ""

if (-not (Test-Path $TestProjectPath)) {
    Write-Error "Test project directory not found: $TestProjectPath"
    Write-Host "Please run create-frontend-test.ps1 first"
    exit 1
}

Write-Host "📁 Generating components in: $TestProjectPath" -ForegroundColor Cyan
Write-Host ""

try {
    Push-Location $TestProjectPath

    # Create models directory
    $modelsDir = "src/app/models"
    New-Item -ItemType Directory -Path $modelsDir -Force | Out-Null
    Write-Host "📂 Created models directory" -ForegroundColor Blue

    # Create services directory  
    $servicesDir = "src/app/services"
    New-Item -ItemType Directory -Path $servicesDir -Force | Out-Null
    Write-Host "📂 Created services directory" -ForegroundColor Blue

    # Create components directory
    $componentsDir = "src/app/components"
    New-Item -ItemType Directory -Path $componentsDir -Force | Out-Null
    Write-Host "📂 Created components directory" -ForegroundColor Blue

    Write-Host "✅ Directory structure created" -ForegroundColor Green
    Write-Host ""
    Write-Host "📝 Next, run the following commands to generate the actual files:" -ForegroundColor Cyan
    Write-Host "   .\generate-test-models.ps1" -ForegroundColor Gray
    Write-Host "   .\generate-test-services.ps1" -ForegroundColor Gray  
    Write-Host "   .\generate-test-components.ps1" -ForegroundColor Gray
}
catch {
    Write-Error "Failed to create directory structure: $_"
    exit 1
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "🎯 Directory structure ready for test components!" -ForegroundColor Green