# Migration Guide: Angular OpenMcpUI → OpenMcpHub Integration

## 🎯 Overview
This guide helps you migrate your existing Angular OpenMcpUI into the OpenMcpHub project as an integrated frontend solution.

## 📁 Project Structure After Migration

```
OpenMcpHub/
├── backend/                    # FastAPI + SQLModel backend
├── frontend/                   # Angular OpenMcpUI (migrated)
│   ├── src/
│   │   ├── app/
│   │   │   ├── components/     # Existing Angular components
│   │   │   ├── services/       # API services (to be updated)
│   │   │   ├── models/         # TypeScript interfaces
│   │   │   └── pages/          # Page components
│   │   ├── assets/
│   │   └── environments/
│   ├── angular.json
│   ├── package.json
│   └── tsconfig.json
├── infra/                      # Terraform infrastructure
├── docker-compose.yml          # Local development
└── azure.yaml                  # Azure deployment
```

## 🚀 Migration Steps

### Step 1: Copy Angular Project
```powershell
# From your current Angular OpenMcpUI project
# Copy the entire project to the frontend folder

# If your Angular project is in a separate repository:
cd c:\projects\
git clone https://github.com/YourUsername/OpenMcpUI.git temp-openmcpui
Copy-Item -Path "temp-openmcpui\*" -Destination "OpenMcpHub\frontend\" -Recurse -Force
Remove-Item temp-openmcpui -Recurse -Force

# Or if it's local:
Copy-Item -Path "c:\path\to\your\OpenMcpUI\*" -Destination "c:\projects\OpenMcpHub\frontend\" -Recurse -Force
```

### Step 2: Update Angular Configuration

#### Update `frontend/angular.json`
```json
{
  "projects": {
    "frontend": {
      "architect": {
        "serve": {
          "builder": "@angular/build:dev-server",
          "configurations": {
            "development": {
              "buildTarget": "frontend:build:development",
              "proxyConfig": "proxy.conf.json"
            }
          }
        }
      }
    }
  }
}
```

#### Create `frontend/proxy.conf.json`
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

#### Update `frontend/src/environments/environment.ts`
```typescript
export const environment = {
  production: false,
  apiBaseUrl: 'http://localhost:8000/api/v1',
  version: '2.0.0'
};
```

#### Update `frontend/src/environments/environment.prod.ts`
```typescript
export const environment = {
  production: true,
  apiBaseUrl: '/api/v1', // Relative URL for production
  version: '2.0.0'
};
```

### Step 3: Create New TypeScript Models

#### `frontend/src/app/models/mcp-server.model.ts`
```typescript
export interface McpServer {
  id: number;
  name: string;
  description?: string;
  server_type: 'file' | 'database' | 'kafka' | 'messaging' | 'knowledge' | 
               'filesystem' | 'monitoring' | 'api' | 'custom';
  configuration: Record<string, any>;
  status: 'active' | 'inactive' | 'error' | 'configuring';
  
  // NEW: Official server support
  is_official: boolean;
  repository_url?: string;
  installation_method?: 'npm' | 'remote' | 'docker';
  package_name?: string;
  package_version?: string;
  
  created_at: string;
  updated_at: string;
  created_by?: string;
}

export interface McpServerCreate {
  name: string;
  description?: string;
  server_type: string;
  configuration: Record<string, any>;
  endpoint_url?: string;
  port?: number;
  use_ssl?: boolean;
}

export interface McpConnection {
  id: number;
  server_id: number;
  connection_id: string;
  client_ip?: string;
  user_agent?: string;
  protocol_version?: string;
  status: string;
  connected_at: string;
  last_activity: string;
  disconnected_at?: string;
}
```

#### `frontend/src/app/models/official-server.model.ts`
```typescript
export interface OfficialServerRegistry {
  official_servers: Record<string, OfficialServer>;
  community_servers: Record<string, OfficialServer>;
  categories: Record<string, ServerCategory>;
}

export interface OfficialServer {
  name: string;
  type: string;
  description: string;
  category: string;
  status: 'official' | 'community';
  installation: {
    method: 'npm' | 'remote' | 'docker';
    package?: string;
    endpoint?: string;
  };
  capabilities: string[];
  configuration: {
    required_env?: string[];
    optional_env?: string[];
    required_args?: string[];
  };
  repository?: string;
}

export interface ServerCategory {
  display_name: string;
  description: string;
  icon: string;
}

export interface InstallationGuide {
  server_name: string;
  display_name: string;
  installation_method: string;
  prerequisites: string[];
  installation_steps: string[];
  configuration_steps: string[];
  example_usage: string[];
  troubleshooting: string[];
}
```

### Step 4: Update API Services

#### Create `frontend/src/app/services/api.service.ts`
```typescript
import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError, retry } from 'rxjs/operators';
import { environment } from '../../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private readonly baseUrl = environment.apiBaseUrl;

  constructor(private http: HttpClient) {}

  private handleError(error: HttpErrorResponse) {
    console.error('API Error:', error);
    return throwError(() => error);
  }

  get<T>(endpoint: string): Observable<T> {
    return this.http.get<T>(`${this.baseUrl}${endpoint}`)
      .pipe(
        retry(1),
        catchError(this.handleError)
      );
  }

  post<T>(endpoint: string, data: any): Observable<T> {
    return this.http.post<T>(`${this.baseUrl}${endpoint}`, data)
      .pipe(catchError(this.handleError));
  }

  put<T>(endpoint: string, data: any): Observable<T> {
    return this.http.put<T>(`${this.baseUrl}${endpoint}`, data)
      .pipe(catchError(this.handleError));
  }

  delete<T>(endpoint: string): Observable<T> {
    return this.http.delete<T>(`${this.baseUrl}${endpoint}`)
      .pipe(catchError(this.handleError));
  }
}
```

#### Create `frontend/src/app/services/mcp-server.service.ts`
```typescript
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { ApiService } from './api.service';
import { McpServer, McpServerCreate, McpConnection } from '../models/mcp-server.model';

@Injectable({
  providedIn: 'root'
})
export class McpServerService {
  constructor(private api: ApiService) {}

  // Basic CRUD operations
  getServers(): Observable<McpServer[]> {
    return this.api.get<McpServer[]>('/servers');
  }

  getServer(id: number): Observable<McpServer> {
    return this.api.get<McpServer>(`/servers/${id}`);
  }

  createServer(server: McpServerCreate): Observable<McpServer> {
    return this.api.post<McpServer>('/servers', server);
  }

  updateServer(id: number, server: Partial<McpServer>): Observable<McpServer> {
    return this.api.put<McpServer>(`/servers/${id}`, server);
  }

  deleteServer(id: number): Observable<void> {
    return this.api.delete<void>(`/servers/${id}`);
  }

  // Server management
  startServer(id: number): Observable<void> {
    return this.api.post<void>(`/servers/${id}/start`, {});
  }

  stopServer(id: number): Observable<void> {
    return this.api.post<void>(`/servers/${id}/stop`, {});
  }

  restartServer(id: number): Observable<void> {
    return this.api.post<void>(`/servers/${id}/restart`, {});
  }

  // Health check
  checkServerHealth(id: number): Observable<any> {
    return this.api.get<any>(`/servers/${id}/health`);
  }

  // Connections
  getServerConnections(id: number): Observable<McpConnection[]> {
    return this.api.get<McpConnection[]>(`/servers/${id}/connections`);
  }
}
```

#### Create `frontend/src/app/services/official-server.service.ts`
```typescript
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { ApiService } from './api.service';
import { 
  OfficialServerRegistry, 
  OfficialServer, 
  ServerCategory, 
  InstallationGuide 
} from '../models/official-server.model';

@Injectable({
  providedIn: 'root'
})
export class OfficialServerService {
  constructor(private api: ApiService) {}

  // Registry operations
  getRegistry(): Observable<OfficialServerRegistry> {
    return this.api.get<OfficialServerRegistry>('/official-servers/registry');
  }

  getCategories(): Observable<Record<string, ServerCategory>> {
    return this.api.get<Record<string, ServerCategory>>('/official-servers/categories');
  }

  getServersByCategory(category: string): Observable<Record<string, OfficialServer>> {
    return this.api.get<Record<string, OfficialServer>>(`/official-servers/category/${category}`);
  }

  // Server details
  getServerConfig(serverName: string): Observable<OfficialServer> {
    return this.api.get<OfficialServer>(`/official-servers/server/${serverName}/config`);
  }

  getServerStatus(serverName: string): Observable<any> {
    return this.api.get<any>(`/official-servers/server/${serverName}/status`);
  }

  // Installation
  syncOfficialServers(): Observable<any> {
    return this.api.post<any>('/official-servers/sync', {});
  }

  installServer(serverName: string, config?: any): Observable<any> {
    return this.api.post<any>(`/official-servers/server/${serverName}/install`, config || {});
  }

  // Recommendations and guides
  getRecommendations(filters?: any): Observable<any[]> {
    const query = filters ? `?${new URLSearchParams(filters)}` : '';
    return this.api.get<any[]>(`/official-servers/recommendations${query}`);
  }

  getInstallationGuide(serverName: string): Observable<InstallationGuide> {
    return this.api.get<InstallationGuide>(`/official-servers/installation-guide/${serverName}`);
  }
}
```

### Step 5: Update Docker Configuration

#### Update `docker-compose.yml`
```yaml
  # Frontend (Angular OpenMcpUI)
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    environment:
      - NODE_ENV=${NODE_ENV:-development}
    ports:
      - "4200:4200"
    depends_on:
      - backend
    networks:
      - mcphub-network
    volumes:
      - ./frontend:/app
      - node_modules:/app/node_modules
    command: ng serve --host 0.0.0.0 --port 4200 --disable-host-check
    restart: unless-stopped
```

#### Create `frontend/Dockerfile`
```dockerfile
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
```

### Step 6: Update Azure Deployment

#### Update `azure.yaml`
```yaml
services:
  backend:
    project: ./backend
    language: python
    host: appservice
    
  frontend:
    project: ./frontend
    language: js
    host: appservice
    hooks:
      prerestore:
        shell: pwsh
        run: |
          npm ci
      predeploy:
        shell: pwsh
        run: |
          ng build --configuration production
```

#### Update Terraform for Angular

Update `infra/resources.tf`:
```hcl
# App Service for Frontend (Angular)
resource "azurerm_linux_web_app" "frontend" {
  name                = "${local.resource_prefix}-frontend"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_service_plan.main.location
  service_plan_id     = azurerm_service_plan.main.id

  site_config {
    always_on = var.app_service_plan_sku != "B1" ? true : false

    application_stack {
      node_version = "18-lts"
    }
  }

  app_settings = {
    "WEBSITES_ENABLE_APP_SERVICE_STORAGE" = "false"
    "WEBSITES_PORT"                       = "4200"
    "SCM_DO_BUILD_DURING_DEPLOYMENT"     = "true"
    
    # Angular configuration
    "NODE_ENV"                            = "production"
  }

  tags = local.common_tags
}
```

## 🔄 Migration Checklist

### Pre-Migration
- [ ] Backup your current Angular OpenMcpUI project
- [ ] Document existing API endpoints used
- [ ] List current Angular dependencies
- [ ] Note any custom configurations

### During Migration  
- [ ] Copy Angular project to `frontend/` folder
- [ ] Update `angular.json` configuration
- [ ] Create proxy configuration for local development
- [ ] Update environment configurations
- [ ] Create new TypeScript models for backend API
- [ ] Update or create API services
- [ ] Test local development setup

### Post-Migration
- [ ] Test `ng serve` works with backend proxy
- [ ] Verify API calls work with new endpoints  
- [ ] Test Docker Compose setup
- [ ] Update Azure deployment configuration
- [ ] Test production build process

## 🧪 Testing After Migration

### Local Development Test
```powershell
# Start backend
docker-compose up -d backend database kafka
# (Optional) start redis if you need it: docker-compose up -d redis

# Start Angular frontend
cd frontend
npm install
ng serve

# Test integration
# Frontend: http://localhost:4200
# Backend API: http://localhost:8000/api/v1
```

### Full Stack Test
```powershell
# Start everything with Docker
docker-compose up -d

# Test both services
# Frontend: http://localhost:4200  
# Backend: http://localhost:8000
```

## 🚀 Benefits After Migration

### Development Benefits
- ✅ **Single Repository**: Everything in one place
- ✅ **Integrated Development**: Backend and frontend together
- ✅ **Shared Configuration**: Docker Compose, Azure deployment
- ✅ **Modern Backend**: FastAPI + SQLModel + Official MCP servers
- ✅ **Kafka KRaft**: No Zookeeper dependency

### Deployment Benefits  
- ✅ **Unified Azure Deployment**: Single `azd up` command
- ✅ **Terraform Infrastructure**: Modern IaC
- ✅ **Container Support**: Both services containerized
- ✅ **Monitoring Integration**: Prometheus + Grafana

### API Benefits
- ✅ **Official Server Support**: Confluent Kafka, Microsoft, Atlassian
- ✅ **Type Safety**: SQLModel generates OpenAPI specs
- ✅ **Auto Documentation**: FastAPI Swagger UI
- ✅ **Modern Architecture**: Async, scalable, maintainable

Your Angular OpenMcpUI will become a powerful frontend for the modern MCPHub backend with official MCP server support! 🎉