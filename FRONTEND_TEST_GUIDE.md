# Frontend Test Project Guide

## 🎯 Overview

This guide helps you create and test a separate Angular project for testing integration with the MCPHub FastAPI backend, without affecting your existing Angular OpenMcpUI.

## 🚀 Quick Start (One Command)

```powershell
# Create complete test project in one go
.\create-complete-frontend-test.ps1
```

This creates a fully configured Angular test project with:
- ✅ Proxy configuration for backend API
- ✅ Environment setup
- ✅ Angular Material
- ✅ Directory structure
- ✅ Documentation

## 📋 Step-by-Step Alternative

If you prefer more control, use individual scripts:

### 1. Create Test Project
```powershell
.\create-frontend-test.ps1 -ProjectName "my-test" -TestDir "my-test-dir"
```

### 2. Configure Integration
```powershell
.\configure-frontend-test.ps1 -TestDir "my-test-dir"  
```

### 3. Setup Directory Structure
```powershell
.\setup-frontend-test-structure.ps1 -TestDir "my-test-dir"
```

## 🧪 Testing Integration

### Validate Backend Connection
```powershell
# Test if backend is running and accessible
.\test-frontend-integration.ps1 -TestDir "frontend-test"
```

### Start Backend Services
```powershell
# Start all required backend services
docker-compose up -d backend database kafka
# (Optional) start redis if you need it: docker-compose up -d redis
```

### Start Test Frontend
```powershell
cd frontend-test
npm start
# or ng serve
```

## 📁 Project Structure After Setup

```
frontend-test/
├── src/
│   ├── app/
│   │   ├── components/     # Ready for test components
│   │   ├── services/       # Ready for API services
│   │   ├── models/         # Ready for TypeScript models
│   │   └── ...
│   └── environments/       # Configured for MCPHub
├── proxy.conf.json         # Backend proxy configuration
├── angular.json           # Updated with proxy config
├── package.json           # With Angular Material
└── README.md             # Test project documentation
```

## 🔧 Configuration Details

### Proxy Configuration (`proxy.conf.json`)
```json
{
  "/api/*": {
    "target": "http://localhost:8000",
    "secure": true,
    "changeOrigin": true,
    "logLevel": "debug"
  }
}
```

### Environment Setup
- **Development**: API calls to `http://localhost:8000/api/v1`
- **Production**: API calls to `/api/v1` (relative)
- **Proxy**: Forwards `/api/*` to backend during development

### Available Endpoints (via proxy)
- `GET /api/v1/health` - Backend health check
- `GET /api/v1/servers` - List MCP servers
- `POST /api/v1/servers` - Create MCP server
- `GET /api/v1/official-servers/registry` - Official servers
- `GET /api/v1/official-servers/categories` - Server categories

## 🧪 Testing API Integration

### 1. Basic Health Check
Open browser console at `http://localhost:4200`:
```javascript
fetch('/api/v1/health')
  .then(response => response.json())
  .then(data => console.log('Backend health:', data));
```

### 2. Test Server Listing
```javascript
fetch('/api/v1/servers')
  .then(response => response.json())
  .then(data => console.log('Servers:', data))
  .catch(error => console.error('Error:', error));
```

### 3. Test Official Servers
```javascript
fetch('/api/v1/official-servers/registry')
  .then(response => response.json())
  .then(data => console.log('Official servers:', data))
  .catch(error => console.error('Error:', error));
```

### 4. Test Error Handling
```javascript
// Test non-existent endpoint
fetch('/api/v1/nonexistent')
  .then(response => {
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    return response.json();
  })
  .catch(error => console.error('Expected error:', error));
```

## 🎨 Adding Test Components

### Create a Simple Test Component
```powershell
cd frontend-test
ng generate component components/server-test --skip-tests
```

### Example Test Component Code
```typescript
// src/app/components/server-test/server-test.component.ts
import { Component, OnInit } from '@angular/core';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-server-test',
  template: `
    <h2>MCPHub Backend Test</h2>
    
    <button (click)="testHealth()">Test Health</button>
    <button (click)="testServers()">Test Servers</button>
    <button (click)="testOfficialServers()">Test Official Servers</button>
    
    <pre>{{ result | json }}</pre>
  `
})
export class ServerTestComponent implements OnInit {
  result: any = null;

  constructor(private http: HttpClient) {}

  ngOnInit() {
    this.testHealth();
  }

  testHealth() {
    this.http.get('/api/v1/health').subscribe({
      next: (data) => this.result = { endpoint: 'health', data },
      error: (error) => this.result = { endpoint: 'health', error: error.message }
    });
  }

  testServers() {
    this.http.get('/api/v1/servers').subscribe({
      next: (data) => this.result = { endpoint: 'servers', data },
      error: (error) => this.result = { endpoint: 'servers', error: error.message }
    });
  }

  testOfficialServers() {
    this.http.get('/api/v1/official-servers/registry').subscribe({
      next: (data) => this.result = { endpoint: 'official-servers', data },
      error: (error) => this.result = { endpoint: 'official-servers', error: error.message }
    });
  }
}
```

## 🐛 Troubleshooting

### Backend Connection Issues
1. **Check backend is running**:
   ```powershell
   docker-compose ps
   curl http://localhost:8000/health
   ```

2. **Check proxy configuration**:
   - Verify `proxy.conf.json` exists
   - Ensure Angular serves with proxy: `ng serve` (not `ng serve --host 0.0.0.0`)

3. **CORS Issues**:
   - Should be handled by proxy automatically
   - If issues persist, check backend CORS settings

### Frontend Issues
1. **Build errors**:
   ```powershell
   cd frontend-test
   npm install
   ng build --configuration development
   ```

2. **Proxy not working**:
   - Restart `ng serve` after changing `proxy.conf.json`
   - Check browser network tab for actual URLs being called

### Docker Issues
1. **Services not starting**:
   ```powershell
   docker-compose down
   docker-compose up -d --build
   ```

2. **Port conflicts**:
   - Check if ports 8000 (backend) or 4200 (frontend) are in use
   - Use `netstat -an | findstr :8000` on Windows

## 📚 Next Steps

### After Successful Testing
1. **Migrate models** from test project to your main Angular OpenMcpUI
2. **Copy service patterns** for API integration  
3. **Update components** to use new FastAPI endpoints
4. **Implement error handling** patterns from test project

### Integration with Main Project
1. Review `ANGULAR_MIGRATION_GUIDE.md` for full migration
2. Use test project as reference for API integration
3. Test each feature individually before full migration

## 🎯 Benefits of Test Project Approach

- ✅ **Safe Testing**: No risk to existing Angular OpenMcpUI
- ✅ **Isolated Environment**: Test backend integration separately
- ✅ **Quick Iteration**: Fast feedback on API changes
- ✅ **Reference Implementation**: Use as template for migration
- ✅ **Documentation**: Live example of working integration

The test project serves as a sandbox for validating the FastAPI backend integration before modifying your main Angular OpenMcpUI project! 🚀