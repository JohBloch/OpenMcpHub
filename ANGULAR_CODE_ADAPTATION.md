# Angular OpenMcpUI Code Adaptation Guide

## 🎯 Overview
This guide helps you adapt your existing Angular OpenMcpUI components and services to work with the new FastAPI + SQLModel backend.

## 📋 API Endpoint Mapping

### Old vs New API Structure

#### MCP Servers
```typescript
// OLD: If you had these endpoints
GET  /servers                    → GET  /api/v1/servers
POST /servers                    → POST /api/v1/servers  
GET  /servers/:id                → GET  /api/v1/servers/:id
PUT  /servers/:id                → PUT  /api/v1/servers/:id
DELETE /servers/:id              → DELETE /api/v1/servers/:id

// NEW: Additional server management endpoints
POST /api/v1/servers/:id/start   → Start server
POST /api/v1/servers/:id/stop    → Stop server  
POST /api/v1/servers/:id/restart → Restart server
GET  /api/v1/servers/:id/health  → Health check
GET  /api/v1/servers/:id/connections → Active connections
```

#### Official MCP Servers (NEW!)
```typescript
// Registry and discovery
GET  /api/v1/official-servers/registry        → Full server registry
GET  /api/v1/official-servers/categories      → Server categories
GET  /api/v1/official-servers/category/:name  → Servers by category

// Server management  
GET  /api/v1/official-servers/server/:name/config  → Server configuration
GET  /api/v1/official-servers/server/:name/status  → Server availability
POST /api/v1/official-servers/server/:name/install → Install server

// Recommendations
GET  /api/v1/official-servers/recommendations      → Server recommendations
GET  /api/v1/official-servers/installation-guide/:name → Installation guide
```

## 🔄 Component Updates Needed

### 1. Server List Component

#### Old Data Structure (Estimate)
```typescript
interface OldMcpServer {
  id: string;
  name: string;
  endpoint: string;
  status: 'online' | 'offline';
  // ... other properties
}
```

#### New Data Structure
```typescript
interface McpServer {
  id: number;                    // Changed: number instead of string
  name: string;
  description?: string;          // NEW: Optional description
  server_type: string;           // NEW: Categorization
  configuration: Record<string, any>; // NEW: Flexible configuration
  status: 'active' | 'inactive' | 'error' | 'configuring';
  
  // NEW: Official server support
  is_official: boolean;
  repository_url?: string;
  installation_method?: 'npm' | 'remote' | 'docker';
  package_name?: string;
  
  created_at: string;
  updated_at: string;
  created_by?: string;
}
```

#### Component Update Example
```typescript
// OLD component logic
export class ServerListComponent {
  servers: OldMcpServer[] = [];
  
  loadServers() {
    this.http.get<OldMcpServer[]>('/servers').subscribe(servers => {
      this.servers = servers;
    });
  }
}

// NEW component logic  
export class ServerListComponent {
  servers: McpServer[] = [];
  officialServers: Record<string, OfficialServer> = {};
  
  constructor(
    private mcpServerService: McpServerService,
    private officialServerService: OfficialServerService
  ) {}
  
  ngOnInit() {
    this.loadServers();
    this.loadOfficialServers();
  }
  
  loadServers() {
    this.mcpServerService.getServers().subscribe(servers => {
      this.servers = servers;
    });
  }
  
  loadOfficialServers() {
    this.officialServerService.getRegistry().subscribe(registry => {
      this.officialServers = {
        ...registry.official_servers,
        ...registry.community_servers
      };
    });
  }
  
  // NEW: Server management actions
  startServer(server: McpServer) {
    this.mcpServerService.startServer(server.id).subscribe(() => {
      server.status = 'active';
    });
  }
  
  stopServer(server: McpServer) {
    this.mcpServerService.stopServer(server.id).subscribe(() => {
      server.status = 'inactive';
    });
  }
}
```

### 2. Server Creation Component

#### Enhanced Server Creation
```typescript
export class ServerCreateComponent {
  serverTypes = [
    { value: 'file', label: 'File System' },
    { value: 'database', label: 'Database' }, 
    { value: 'kafka', label: 'Apache Kafka' },
    { value: 'messaging', label: 'Messaging' },
    { value: 'knowledge', label: 'Knowledge Base' },
    // ... more types
  ];
  
  officialServers: Record<string, OfficialServer> = {};
  selectedOfficialServer?: OfficialServer;
  
  createForm = this.fb.group({
    name: ['', Validators.required],
    description: [''],
    server_type: ['', Validators.required],
    configuration: [{}],
    
    // NEW: Official server fields
    is_official: [false],
    package_name: [''],
    installation_method: ['npm']
  });
  
  ngOnInit() {
    this.loadOfficialServers();
  }
  
  loadOfficialServers() {
    this.officialServerService.getRegistry().subscribe(registry => {
      this.officialServers = {
        ...registry.official_servers,
        ...registry.community_servers
      };
    });
  }
  
  // NEW: Official server selection
  selectOfficialServer(serverName: string) {
    this.selectedOfficialServer = this.officialServers[serverName];
    
    this.createForm.patchValue({
      name: this.selectedOfficialServer.name,
      description: this.selectedOfficialServer.description,
      server_type: this.selectedOfficialServer.type,
      is_official: true,
      package_name: this.selectedOfficialServer.installation.package,
      installation_method: this.selectedOfficialServer.installation.method
    });
  }
  
  // NEW: Installation guide
  showInstallationGuide(serverName: string) {
    this.officialServerService.getInstallationGuide(serverName)
      .subscribe(guide => {
        // Show guide in dialog or navigate to guide page
      });
  }
  
  onSubmit() {
    if (this.createForm.valid) {
      const server: McpServerCreate = this.createForm.value as McpServerCreate;
      
      this.mcpServerService.createServer(server).subscribe({
        next: (created) => {
          // Success handling
          this.router.navigate(['/servers', created.id]);
        },
        error: (error) => {
          // Error handling with detailed messages
          console.error('Server creation failed:', error);
        }
      });
    }
  }
}
```

### 3. Official Server Browser Component (NEW!)

```typescript
export class OfficialServerBrowserComponent implements OnInit {
  categories: Record<string, ServerCategory> = {};
  selectedCategory?: string;
  servers: Record<string, OfficialServer> = {};
  filteredServers: OfficialServer[] = [];
  
  searchQuery = '';
  
  constructor(private officialServerService: OfficialServerService) {}
  
  ngOnInit() {
    this.loadCategories();
    this.loadAllServers();
  }
  
  loadCategories() {
    this.officialServerService.getCategories().subscribe(categories => {
      this.categories = categories;
    });
  }
  
  loadAllServers() {
    this.officialServerService.getRegistry().subscribe(registry => {
      this.servers = {
        ...registry.official_servers,
        ...registry.community_servers
      };
      this.filterServers();
    });
  }
  
  selectCategory(categoryName: string) {
    this.selectedCategory = categoryName;
    this.filterServers();
  }
  
  filterServers() {
    let servers = Object.values(this.servers);
    
    // Filter by category
    if (this.selectedCategory) {
      servers = servers.filter(s => s.category === this.selectedCategory);
    }
    
    // Filter by search
    if (this.searchQuery) {
      const query = this.searchQuery.toLowerCase();
      servers = servers.filter(s => 
        s.name.toLowerCase().includes(query) ||
        s.description.toLowerCase().includes(query)
      );
    }
    
    this.filteredServers = servers;
  }
  
  installServer(server: OfficialServer) {
    // Show installation dialog/wizard
    this.showInstallationWizard(server);
  }
  
  private showInstallationWizard(server: OfficialServer) {
    // Implementation for installation wizard
    // This could be a dialog with configuration options
  }
}
```

## 🎨 Template Updates

### Server List Template
```html
<!-- OLD: Basic server list -->
<div *ngFor="let server of servers" class="server-card">
  <h3>{{ server.name }}</h3>
  <p>{{ server.endpoint }}</p>
  <span [class]="'status-' + server.status">{{ server.status }}</span>
</div>

<!-- NEW: Enhanced server list with actions -->
<div *ngFor="let server of servers" class="server-card">
  <div class="server-header">
    <h3>{{ server.name }}</h3>
    <span class="server-type">{{ server.server_type }}</span>
    <span class="official-badge" *ngIf="server.is_official">Official</span>
  </div>
  
  <p *ngIf="server.description">{{ server.description }}</p>
  
  <div class="server-status">
    <span [class]="'status-' + server.status">{{ server.status }}</span>
    <small>Updated: {{ server.updated_at | date:'short' }}</small>
  </div>
  
  <!-- NEW: Server actions -->
  <div class="server-actions">
    <button (click)="startServer(server)" 
            [disabled]="server.status === 'active'"
            class="btn btn-success">
      Start
    </button>
    
    <button (click)="stopServer(server)" 
            [disabled]="server.status !== 'active'"
            class="btn btn-warning">
      Stop
    </button>
    
    <button (click)="restartServer(server)"
            [disabled]="server.status !== 'active'"
            class="btn btn-info">
      Restart
    </button>
    
    <button (click)="viewConnections(server)" 
            class="btn btn-outline">
      Connections
    </button>
  </div>
</div>
```

### Official Server Browser Template
```html
<div class="official-server-browser">
  <!-- Category filter -->
  <div class="category-filter">
    <button *ngFor="let category of categories | keyvalue"
            (click)="selectCategory(category.key)"
            [class.active]="selectedCategory === category.key"
            class="category-btn">
      <i [class]="category.value.icon"></i>
      {{ category.value.display_name }}
    </button>
  </div>
  
  <!-- Search -->
  <div class="search-section">
    <input [(ngModel)]="searchQuery" 
           (ngModelChange)="filterServers()"
           placeholder="Search servers..."
           class="search-input">
  </div>
  
  <!-- Server grid -->
  <div class="server-grid">
    <div *ngFor="let server of filteredServers" class="server-tile">
      <div class="server-info">
        <h4>{{ server.name }}</h4>
        <p>{{ server.description }}</p>
        
        <div class="server-meta">
          <span class="badge" [class]="'badge-' + server.status">
            {{ server.status }}
          </span>
          <span class="method">{{ server.installation.method }}</span>
        </div>
        
        <div class="capabilities">
          <span *ngFor="let cap of server.capabilities" class="capability">
            {{ cap }}
          </span>
        </div>
      </div>
      
      <div class="server-actions">
        <button (click)="installServer(server)" class="btn btn-primary">
          Install
        </button>
        
        <button (click)="viewDetails(server)" class="btn btn-outline">
          Details
        </button>
        
        <a *ngIf="server.repository" 
           [href]="server.repository" 
           target="_blank" 
           class="btn btn-link">
          GitHub
        </a>
      </div>
    </div>
  </div>
</div>
```

## 🔧 Service Updates

### HTTP Interceptor for API Base URL
```typescript
@Injectable()
export class ApiInterceptor implements HttpInterceptor {
  constructor() {}

  intercept(request: HttpRequest<unknown>, next: HttpHandler): Observable<HttpEvent<unknown>> {
    // Don't modify requests that already have full URLs
    if (request.url.startsWith('http')) {
      return next.handle(request);
    }

    // Add API base URL and version prefix
    const apiRequest = request.clone({
      url: `${environment.apiBaseUrl}${request.url}`
    });

    return next.handle(apiRequest);
  }
}
```

### Error Handling Service
```typescript
@Injectable({
  providedIn: 'root'
})
export class ErrorHandlingService {
  
  handleApiError(error: HttpErrorResponse): string {
    if (error.error instanceof ErrorEvent) {
      // Client-side error
      return `Client Error: ${error.error.message}`;
    }
    
    // Server-side error
    switch (error.status) {
      case 400:
        return `Bad Request: ${error.error?.detail || 'Invalid request'}`;
      case 401:
        return 'Unauthorized: Please check your credentials';
      case 403:
        return 'Forbidden: You don\'t have permission';
      case 404:
        return 'Not Found: The requested resource was not found';
      case 422:
        // FastAPI validation error
        if (error.error?.detail && Array.isArray(error.error.detail)) {
          const validationErrors = error.error.detail
            .map((err: any) => `${err.loc.join('.')}: ${err.msg}`)
            .join(', ');
          return `Validation Error: ${validationErrors}`;
        }
        return 'Validation Error: Please check your input';
      case 500:
        return 'Server Error: Please try again later';
      default:
        return `Unexpected Error: ${error.error?.detail || error.message}`;
    }
  }
}
```

## 📦 Package Updates

### New Dependencies to Add
```json
{
  "dependencies": {
    // Existing Angular dependencies...
    
    // NEW: For enhanced functionality
    "@angular/cdk": "^16.0.0",           // For UI components
    "ngx-toastr": "^17.0.0",            // For notifications  
    "ng-zorro-antd": "^16.0.0",         // UI component library (optional)
    "monaco-editor": "^0.44.0",         // For configuration editing
    "yaml": "^2.3.4"                    // For YAML config parsing
  }
}
```

## 🧪 Testing Updates

### Component Testing
```typescript
// Updated test for server list component
describe('ServerListComponent', () => {
  let component: ServerListComponent;
  let mcpServerService: jasmine.SpyOf<McpServerService>;
  let officialServerService: jasmine.SpyOf<OfficialServerService>;

  beforeEach(() => {
    const mcpSpy = jasmine.createSpyObj('McpServerService', ['getServers', 'startServer', 'stopServer']);
    const officialSpy = jasmine.createSpyObj('OfficialServerService', ['getRegistry']);

    TestBed.configureTestingModule({
      declarations: [ServerListComponent],
      providers: [
        { provide: McpServerService, useValue: mcpSpy },
        { provide: OfficialServerService, useValue: officialSpy }
      ]
    });

    mcpServerService = TestBed.inject(McpServerService) as jasmine.SpyOf<McpServerService>;
    officialServerService = TestBed.inject(OfficialServerService) as jasmine.SpyOf<OfficialServerService>;
  });

  it('should load servers and official servers on init', () => {
    const mockServers: McpServer[] = [
      { id: 1, name: 'Test Server', server_type: 'file', status: 'active', /* ... */ }
    ];
    
    const mockRegistry: OfficialServerRegistry = {
      official_servers: { 'kafka-mcp': { /* ... */ } },
      community_servers: {},
      categories: {}
    };

    mcpServerService.getServers.and.returnValue(of(mockServers));
    officialServerService.getRegistry.and.returnValue(of(mockRegistry));

    component.ngOnInit();

    expect(component.servers).toEqual(mockServers);
    expect(component.officialServers).toEqual(mockRegistry.official_servers);
  });
});
```

This guide should help you adapt your existing Angular OpenMcpUI code to work seamlessly with the new FastAPI backend! 🚀