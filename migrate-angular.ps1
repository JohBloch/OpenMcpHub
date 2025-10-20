# Angular OpenMcpUI Migration Script
# This script helps migrate your existing Angular OpenMcpUI to the OpenMcpHub project

param(
    [Parameter(Mandatory=$true)]
    [string]$SourcePath,
    
    [Parameter(Mandatory=$false)]
    [switch]$Backup = $true,
    
    [Parameter(Mandatory=$false)]
    [switch]$Setup = $true
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$FrontendPath = Join-Path $ProjectRoot "frontend"

Write-Host "🚀 Angular OpenMcpUI Migration Script" -ForegroundColor Green
Write-Host "=================================="
Write-Host ""

# Validate source path
if (-not (Test-Path $SourcePath)) {
    Write-Error "Source path does not exist: $SourcePath"
    exit 1
}

# Check if it looks like an Angular project
$angularJsonPath = Join-Path $SourcePath "angular.json"
$packageJsonPath = Join-Path $SourcePath "package.json"

if (-not (Test-Path $angularJsonPath) -or -not (Test-Path $packageJsonPath)) {
    Write-Warning "This doesn't appear to be an Angular project. Are you sure?"
    $continue = Read-Host "Continue anyway? (y/N)"
    if ($continue -ne "y" -and $continue -ne "Y") {
        exit 0
    }
}

Write-Host "📁 Source Path: $SourcePath" -ForegroundColor Cyan
Write-Host "📁 Target Path: $FrontendPath" -ForegroundColor Cyan
Write-Host ""

# Step 1: Backup existing frontend if it exists
if ($Backup -and (Test-Path $FrontendPath)) {
    $backupPath = "${FrontendPath}_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
    Write-Host "💾 Creating backup at: $backupPath" -ForegroundColor Yellow
    
    try {
        Move-Item -Path $FrontendPath -Destination $backupPath
        Write-Host "✅ Backup created successfully" -ForegroundColor Green
    }
    catch {
        Write-Error "Failed to create backup: $_"
        exit 1
    }
}

# Step 2: Copy Angular project
Write-Host "📂 Copying Angular project..." -ForegroundColor Blue

try {
    # Create frontend directory
    New-Item -ItemType Directory -Path $FrontendPath -Force | Out-Null
    
    # Copy all files
    Copy-Item -Path (Join-Path $SourcePath "*") -Destination $FrontendPath -Recurse -Force
    Write-Host "✅ Files copied successfully" -ForegroundColor Green
}
catch {
    Write-Error "Failed to copy files: $_"
    exit 1
}

# Step 3: Setup configuration files
if ($Setup) {
    Write-Host "⚙️ Setting up configuration..." -ForegroundColor Blue
    
    # Create proxy.conf.json
    $proxyConfig = @{
        "/api/*" = @{
            target = "http://localhost:8000"
            secure = $true
            changeOrigin = $true
            logLevel = "debug"
        }
    }
    
    $proxyConfigPath = Join-Path $FrontendPath "proxy.conf.json"
    $proxyConfig | ConvertTo-Json -Depth 3 | Set-Content -Path $proxyConfigPath -Encoding UTF8
    Write-Host "  ✅ Created proxy.conf.json" -ForegroundColor Green
    
    # Update environments
    $environmentsPath = Join-Path $FrontendPath "src\environments"
    
    if (Test-Path $environmentsPath) {
        # Development environment
        $devEnvPath = Join-Path $environmentsPath "environment.ts"
        $devEnvironment = @"
export const environment = {
  production: false,
  apiBaseUrl: 'http://localhost:8000/api/v1',
  version: '2.0.0'
};
"@
        Set-Content -Path $devEnvPath -Value $devEnvironment -Encoding UTF8
        Write-Host "  ✅ Updated environment.ts" -ForegroundColor Green
        
        # Production environment
        $prodEnvPath = Join-Path $environmentsPath "environment.prod.ts"
        $prodEnvironment = @"
export const environment = {
  production: true,
  apiBaseUrl: '/api/v1',
  version: '2.0.0'
};
"@
        Set-Content -Path $prodEnvPath -Value $prodEnvironment -Encoding UTF8
        Write-Host "  ✅ Updated environment.prod.ts" -ForegroundColor Green
    }
    
    # Create Dockerfile
    $dockerfilePath = Join-Path $FrontendPath "Dockerfile"
    $dockerfile = @"
FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm ci

# Copy source code
COPY . .

# Expose port
EXPOSE 4200

# Start development server
CMD ["ng", "serve", "--host", "0.0.0.0", "--port", "4200", "--disable-host-check"]
"@
    Set-Content -Path $dockerfilePath -Value $dockerfile -Encoding UTF8
    Write-Host "  ✅ Created Dockerfile" -ForegroundColor Green
    
    # Create .dockerignore
    $dockerignorePath = Join-Path $FrontendPath ".dockerignore"
    $dockerignore = @"
node_modules
npm-debug.log
Dockerfile*
.dockerignore
.git
.gitignore
README.md
.env
.nyc_output
coverage
.coverage
.coverage.*
"@
    Set-Content -Path $dockerignorePath -Value $dockerignore -Encoding UTF8
    Write-Host "  ✅ Created .dockerignore" -ForegroundColor Green
}

# Step 4: Install dependencies
Write-Host "📦 Installing dependencies..." -ForegroundColor Blue

try {
    Push-Location $FrontendPath
    
    # Check if npm is available
    $npmVersion = npm --version 2>$null
    if (-not $npmVersion) {
        Write-Warning "npm is not installed or not in PATH. Please install Node.js and npm."
        Write-Host "Skipping dependency installation." -ForegroundColor Yellow
    }
    else {
        Write-Host "  Using npm version: $npmVersion" -ForegroundColor Cyan
        npm install
        Write-Host "  ✅ Dependencies installed" -ForegroundColor Green
    }
}
catch {
    Write-Warning "Failed to install dependencies: $_"
    Write-Host "You may need to run 'npm install' manually in the frontend directory." -ForegroundColor Yellow
}
finally {
    Pop-Location
}

# Step 5: Update angular.json for proxy
Write-Host "🔧 Updating Angular configuration..." -ForegroundColor Blue

$angularJsonPath = Join-Path $FrontendPath "angular.json"
if (Test-Path $angularJsonPath) {
    try {
        $angularJson = Get-Content -Path $angularJsonPath -Raw | ConvertFrom-Json
        
        # Find the project (assuming first project or looking for common names)
        $projectName = ($angularJson.projects | Get-Member -MemberType NoteProperty | Select-Object -First 1).Name
        
        if ($angularJson.projects.$projectName.architect.serve.configurations) {
            if (-not $angularJson.projects.$projectName.architect.serve.configurations.development) {
                $angularJson.projects.$projectName.architect.serve.configurations | Add-Member -MemberType NoteProperty -Name "development" -Value @{}
            }
            
            $angularJson.projects.$projectName.architect.serve.configurations.development | Add-Member -MemberType NoteProperty -Name "proxyConfig" -Value "proxy.conf.json" -Force
        }
        
        $angularJson | ConvertTo-Json -Depth 10 | Set-Content -Path $angularJsonPath -Encoding UTF8
        Write-Host "  ✅ Updated angular.json with proxy configuration" -ForegroundColor Green
    }
    catch {
        Write-Warning "Failed to update angular.json automatically: $_"
        Write-Host "  Please add proxyConfig manually to angular.json" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "🎉 Migration completed successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "📝 Next steps:" -ForegroundColor Cyan
Write-Host "  1. Review the ANGULAR_MIGRATION_GUIDE.md for detailed instructions"
Write-Host "  2. Update your API services to use the new FastAPI endpoints"
Write-Host "  3. Test the integration:"
Write-Host ""
Write-Host "     # Start backend services:" -ForegroundColor Gray
Write-Host "     docker-compose up -d backend database kafka" -ForegroundColor Gray
Write-Host "     (Optional) to start redis: docker-compose up -d redis" -ForegroundColor DarkGray
Write-Host ""
Write-Host "     # Start Angular frontend:" -ForegroundColor Gray
Write-Host "     cd frontend" -ForegroundColor Gray
Write-Host "     ng serve" -ForegroundColor Gray
Write-Host ""
Write-Host "  4. Visit http://localhost:4200 to test your migrated frontend" -ForegroundColor Gray
Write-Host ""
Write-Host "💡 For full documentation, see:" -ForegroundColor Yellow
Write-Host "   - ANGULAR_MIGRATION_GUIDE.md (detailed migration guide)"
Write-Host "   - OPENMCPUI_IMPLEMENTATION_PROMPT.md (implementation details)"
Write-Host "   - TESTING_README.md (testing instructions)"