import { Component, computed, inject, signal } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive } from '@angular/router';
import { CommonModule } from '@angular/common';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatMenuModule } from '@angular/material/menu';
import { MatDividerModule } from '@angular/material/divider';
import { AuthService, User } from '../core/auth/auth.service';
import { ClientContextService } from '../core/services/client-context.service';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';
import { McpServerService } from '../core/services/mcp-server.service';
import { McpServer } from '../core/models/mcp-server.types';
import { Router } from '@angular/router';

@Component({
  selector: 'app-layout',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive, MatButtonModule, MatIconModule, MatMenuModule, MatDividerModule],
  template: `
    <div class="app-layout">
      <header class="app-header">
        <nav class="nav">
          <a mat-button routerLink="/dashboard" routerLinkActive="active">Dashboard</a>
          <button mat-button [matMenuTriggerFor]="clientMenu">
            <mat-icon>hub</mat-icon>
            Client
          </button>
          <mat-menu #clientMenu="matMenu">
            <button mat-menu-item routerLink="/client/console">
              <mat-icon>terminal</mat-icon>
              Console
            </button>
            <button mat-menu-item routerLink="/client/select">
              <mat-icon>list</mat-icon>
              Select (page)
            </button>
            <mat-divider></mat-divider>
            <div class="menu-section">Servers</div>
            <ng-container *ngIf="servers().length; else noServers">
              <button mat-menu-item *ngFor="let s of servers()" (click)="pickServer(s)">
                <mat-icon>dns</mat-icon>
                <span>{{ s.name }}</span>
              </button>
            </ng-container>
            <ng-template #noServers>
              <button mat-menu-item disabled>
                <mat-icon>info</mat-icon>
                No servers yet
              </button>
            </ng-template>
          </mat-menu>
          <ng-container *ngIf="isAdmin()">
            <button mat-button [matMenuTriggerFor]="adminMenu">
              <mat-icon>admin_panel_settings</mat-icon>
              Admin
            </button>
            <mat-menu #adminMenu="matMenu">
              <button mat-menu-item routerLink="/admin/servers">
                <mat-icon>dns</mat-icon>
                Servers
              </button>
              <button mat-menu-item routerLink="/admin/install">
                <mat-icon>construction</mat-icon>
                Install
              </button>
              <button mat-menu-item routerLink="/admin/create">
                <mat-icon>add_box</mat-icon>
                Create
              </button>
            </mat-menu>
          </ng-container>
        </nav>
        <div class="spacer"></div>
        <div *ngIf="devMockAdmin" class="dev-banner" aria-live="polite">
          <mat-icon inline>warning</mat-icon>
          Dev admin mock enabled
        </div>
        <div class="selected" *ngIf="selectedName() as name">Selected: {{ name }}</div>
        <button mat-button color="primary" routerLink="/auth/login" *ngIf="!(auth.isLoggedIn$ | async)">
          <mat-icon>login</mat-icon>
          Login with Microsoft
        </button>
      </header>
      <router-outlet></router-outlet>
    </div>
  `,
  styles: [`
    .app-layout {
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }
    .app-header { display: flex; align-items: center; padding: 8px 12px; border-bottom: 1px solid #eee; gap: 8px; }
    .nav a.active { font-weight: 600; text-decoration: underline; }
    .spacer { flex: 1; }
    .selected { margin-right: 8px; color: #555; }
    .dev-banner { display: inline-flex; align-items: center; gap: 4px; padding: 2px 8px; border-radius: 12px; background: #fff3cd; color: #8a6d3b; border: 1px solid #ffeeba; }
  `]
})
export class LayoutComponent {
  protected auth = inject(AuthService);
  private ctx = inject(ClientContextService);
  private http = inject(HttpClient);
  private mcp = inject(McpServerService);
  private router = inject(Router);
  readonly selectedName = computed(() => this.ctx.selectedServer()?.name ?? null);
  private _isAdmin = signal(false);
  readonly isAdmin = computed(() => this._isAdmin());
  readonly devMockAdmin = environment.devMockAdmin;
  readonly servers = signal<McpServer[]>([]);

  constructor() {
    if (environment.devMockAdmin) {
      this._isAdmin.set(true);
    } else {
      // React to user changes from AuthService first
      this.auth.user$.subscribe((user: User | null) => {
        const groups = user?.groups || [];
        this._isAdmin.set(groups.includes('Administrators'));
      });
      // Also attempt initial me fetch so refreshes reflect current session
      const meUrl = `${environment.apiUrl.replace(/\/$/, '')}/auth/me`;
      this.http.get<{ groups?: string[] }>(meUrl).subscribe({
        next: (me) => this._isAdmin.set((me?.groups || []).includes('Administrators')),
        error: () => this._isAdmin.set(false)
      });
      // Load servers for client quick-select menu
      this.mcp.getServers().subscribe({
        next: (list) => this.servers.set(list || []),
        error: () => this.servers.set([])
      });
    }
  }
  // Login is routed via the Login page now
  pickServer(s: McpServer) {
    this.ctx.setSelected(s);
    this.router.navigate(['/client/console']);
  }
}