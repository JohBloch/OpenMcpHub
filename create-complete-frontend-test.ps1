# Complete Frontend Test Project Setup
# This script creates and configures a complete test project for MCPHub frontend integration

param(
    [Parameter(Mandatory=$false)]
    [string]$ProjectName = "mcphub-frontend-test",
    
    [Parameter(Mandatory=$false)]
    [string]$TestDir = "frontend-test"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TestProjectPath = Join-Path $ProjectRoot $TestDir

Write-Host "🚀 MCPHub Complete Frontend Test Setup" -ForegroundColor Green
Write-Host "======================================="
Write-Host ""
Write-Host "This will create a complete test Angular project for MCPHub integration" -ForegroundColor Cyan
Write-Host ""

# Step 1: Create Angular project
Write-Host "1️⃣ Creating Angular project..." -ForegroundColor Blue

if (Test-Path $TestProjectPath) {
    $overwrite = Read-Host "Test directory exists. Overwrite? (y/N)"
    if ($overwrite -ne "y" -and $overwrite -ne "Y") {
        Write-Host "❌ Cancelled by user" -ForegroundColor Red
        exit 0
    }
    Remove-Item -Path $TestProjectPath -Recurse -Force
}

# Create the Angular project (pin CLI to Angular v20 for compatibility)
Write-Host "📦 Creating Angular project (Angular CLI 20.3.5)..." -ForegroundColor Gray
npx -y @angular/cli@20.3.5 new $ProjectName --directory=$TestProjectPath --routing=true --style=scss --ssr=false --skip-git=true --package-manager=npm --skip-install

if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to create Angular project"
    exit 1
}

Write-Host "✅ Angular project created" -ForegroundColor Green

# Step 2: Navigate and install dependencies
Write-Host ""
Write-Host "2️⃣ Installing dependencies..." -ForegroundColor Blue

try {
    Push-Location $TestProjectPath
    
    # Install base dependencies from generated package.json
    Write-Host "📦 Installing npm dependencies..." -ForegroundColor Gray
    npm install
    
    # Install additional packages
    Write-Host "📦 Installing Angular Material and HTTP client..." -ForegroundColor Gray
    npm install @angular/material @angular/cdk @angular/animations @angular/common

    # Add cross-env and CI-friendly test scripts
    Write-Host "🧪 Adding CI-friendly test setup (cross-env + scripts)..." -ForegroundColor Gray
    npm install -D cross-env

    $pkgPath = Join-Path (Get-Location) "package.json"
    $pkgJson = Get-Content -Path $pkgPath -Raw | ConvertFrom-Json
    if (-not $pkgJson.scripts) { $pkgJson | Add-Member -MemberType NoteProperty -Name scripts -Value @{} }
    $pkgJson.scripts."test:ci" = "cross-env CHROME_BIN=chrome ng test --watch=false --browsers=ChromeHeadless"
    $pkgJson.scripts."test:ci:edge" = "cross-env CHROME_BIN=msedge ng test --watch=false --browsers=ChromeHeadless"
    $pkgJson | ConvertTo-Json -Depth 20 | Set-Content -Path $pkgPath -Encoding UTF8
    
    Write-Host "✅ Dependencies installed" -ForegroundColor Green
}
catch {
    Write-Error "Failed to install dependencies: $_"
    exit 1
}
finally {
    Pop-Location
}

# Step 3: Configure the project
Write-Host ""
Write-Host "3️⃣ Configuring project..." -ForegroundColor Blue

try {
    Push-Location $TestProjectPath

    # Create proxy configuration
    Write-Host "🔧 Creating proxy configuration..." -ForegroundColor Gray
    $proxyConfig = @{
        "/api/*" = @{
            target = "http://localhost:8000"
            secure = $true
            changeOrigin = $true
            logLevel = "debug"
        }
    }
    
    $proxyConfig | ConvertTo-Json -Depth 3 | Set-Content -Path "proxy.conf.json" -Encoding UTF8

    # Update environments
    Write-Host "🌍 Updating environment files..." -ForegroundColor Gray
    
    # Development environment
    $devEnv = @"
export const environment = {
  production: false,
  apiUrl: 'http://localhost:8000/api/v1',
  version: '1.0.0-test'
};
"@
    Set-Content -Path "src/environments/environment.ts" -Value $devEnv -Encoding UTF8
    
    # Production environment
    $prodEnv = @"
export const environment = {
  production: true,
  apiUrl: '/api/v1',
  version: '1.0.0-test'
};
"@
    Set-Content -Path "src/environments/environment.prod.ts" -Value $prodEnv -Encoding UTF8

    # Update angular.json
    Write-Host "📋 Updating Angular configuration..." -ForegroundColor Gray
    $angularJson = Get-Content -Path "angular.json" -Raw | ConvertFrom-Json
    $projectName = ($angularJson.projects | Get-Member -MemberType NoteProperty | Select-Object -First 1).Name
    
    # Ensure proxy is wired for dev server
    if (-not $angularJson.projects.$projectName.architect.serve.options) {
        $angularJson.projects.$projectName.architect.serve | Add-Member -MemberType NoteProperty -Name "options" -Value @{}
    }
    $angularJson.projects.$projectName.architect.serve.options.proxyConfig = "proxy.conf.json"
    if (-not $angularJson.projects.$projectName.architect.serve.configurations.development) {
        $angularJson.projects.$projectName.architect.serve.configurations | Add-Member -MemberType NoteProperty -Name "development" -Value @{
            "buildTarget" = "$projectName`:build:development"
        }
    }
    
    $angularJson | ConvertTo-Json -Depth 20 | Set-Content -Path "angular.json" -Encoding UTF8

    Write-Host "✅ Project configured" -ForegroundColor Green
}
catch {
    Write-Error "Failed to configure project: $_"
    exit 1
}
finally {
    Pop-Location
}

# Step 4: Create test files
Write-Host ""
Write-Host "4️⃣ Creating test files..." -ForegroundColor Blue

try {
    Push-Location $TestProjectPath
    
    # Create directory structure
    New-Item -ItemType Directory -Path "src/app/models" -Force | Out-Null
    New-Item -ItemType Directory -Path "src/app/services" -Force | Out-Null
    New-Item -ItemType Directory -Path "src/app/components" -Force | Out-Null
    
    Write-Host "📂 Created directory structure" -ForegroundColor Gray
    Write-Host "✅ Test files structure ready" -ForegroundColor Green
}
catch {
    Write-Error "Failed to create test files: $_"
    exit 1
}
finally {
    Pop-Location
}

# Step 5: Create README for the test project
Write-Host ""
Write-Host "5️⃣ Creating documentation..." -ForegroundColor Blue

$testReadme = @"
# MCPHub Frontend Test Project

This is a test Angular project for testing integration with the MCPHub FastAPI backend.

## 🚀 Quick Start

### Prerequisites
- Backend services running: ``docker-compose up -d backend database kafka``
    (Optional) start redis: ``docker-compose up -d redis``

### Start Development Server
``````bash
npm start
# or
ng serve

# Run unit tests (headless)
npm run test:ci
``````

The application will be available at: http://localhost:4200

## 🔧 Configuration

### API Integration
- **Proxy Configuration**: ``proxy.conf.json`` forwards ``/api/*`` calls to ``http://localhost:8000``
- **Environment**: ``src/environments/environment.ts`` contains API base URL
- **CORS**: Handled automatically by proxy during development

### Available API Endpoints (via proxy)
- ``GET /api/v1/servers`` - List MCP servers
- ``POST /api/v1/servers`` - Create new server
- ``GET /api/v1/official-servers/registry`` - Get official servers
- ``GET /api/v1/health`` - Backend health check

## 🧪 Testing Backend Integration

### 1. Test API Connection
Open browser console and run:
``````javascript
fetch('/api/v1/health')
  .then(response => response.json())
  .then(data => console.log('Backend health:', data));
``````

### 2. Test Server Listing
``````javascript
fetch('/api/v1/servers')
  .then(response => response.json())  
  .then(data => console.log('Servers:', data));
``````

### 3. Test Official Servers
``````javascript
fetch('/api/v1/official-servers/registry')
  .then(response => response.json())
  .then(data => console.log('Official servers:', data));
``````

## 📂 Project Structure

``````
src/
├── app/
│   ├── components/     # Test components (to be created)
│   ├── services/       # API services (to be created)  
│   ├── models/         # TypeScript interfaces (to be created)
│   └── ...
├── environments/       # Environment configuration
└── ...
``````

## 🎯 Next Steps

1. **Create Models**: Add TypeScript interfaces matching the backend API
2. **Create Services**: Add Angular services for API integration
3. **Create Components**: Add test components to demonstrate functionality
4. **Test Integration**: Verify all API calls work correctly

## 🐛 Troubleshooting

### Backend Connection Issues
- Ensure backend is running: ``docker-compose ps``
- Check backend health: ``curl http://localhost:8000/api/v1/health``
- Verify proxy configuration in ``proxy.conf.json``

### CORS Issues  
- Should be handled automatically by proxy
- If issues persist, check backend CORS configuration

### Build Issues
- Run: ``npm install`` to ensure all dependencies are installed
- Check Angular CLI version: ``ng version``

## 📚 Documentation

- [MCPHub Backend API](http://localhost:8000/docs) - FastAPI Swagger UI
- [Angular CLI](https://angular.io/cli) - Angular documentation
- [Migration Guide](../ANGULAR_MIGRATION_GUIDE.md) - Full migration documentation
"@

Set-Content -Path (Join-Path $TestProjectPath "README.md") -Value $testReadme -Encoding UTF8
Write-Host "📚 Created README.md documentation" -ForegroundColor Gray
Write-Host "✅ Documentation created" -ForegroundColor Green

# Final summary
Write-Host ""
Write-Host "🎉 Frontend Test Project Setup Complete!" -ForegroundColor Green
Write-Host "=========================================" 
Write-Host ""
Write-Host "📁 Test Project Location: $TestProjectPath" -ForegroundColor Cyan
Write-Host ""
Write-Host "🚀 To start testing:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1️⃣ Start the backend services:" -ForegroundColor White
    Write-Host "   docker-compose up -d backend database kafka" -ForegroundColor Gray
    Write-Host "   (Optional) docker-compose up -d redis" -ForegroundColor DarkGray
Write-Host ""
Write-Host "2️⃣ Navigate to test project:" -ForegroundColor White  
Write-Host "   cd $TestDir" -ForegroundColor Gray
Write-Host ""
Write-Host "3️⃣ Start the Angular development server:" -ForegroundColor White
Write-Host "   npm start" -ForegroundColor Gray
Write-Host "   # or ng serve" -ForegroundColor DarkGray
Write-Host ""
Write-Host "4️⃣ Open your browser:" -ForegroundColor White
Write-Host "   http://localhost:4200" -ForegroundColor Gray
Write-Host ""
Write-Host "💡 Features included:" -ForegroundColor Yellow
Write-Host "   ✅ Proxy configuration for backend API" -ForegroundColor Green
Write-Host "   ✅ Environment setup for development and production" -ForegroundColor Green
Write-Host "   ✅ Angular Material ready for UI components" -ForegroundColor Green
Write-Host "   ✅ HTTP client configured for API calls" -ForegroundColor Green
Write-Host "   ✅ Directory structure for models, services, and components" -ForegroundColor Green
Write-Host "   ✅ Comprehensive documentation" -ForegroundColor Green
Write-Host ""
Write-Host "📚 Read the README.md in the test project for detailed instructions!" -ForegroundColor Cyan