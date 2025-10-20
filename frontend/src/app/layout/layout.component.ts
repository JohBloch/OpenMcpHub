import { Component, computed, inject, signal } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive } from '@angular/router';
import { CommonModule } from '@angular/common';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatMenuModule } from '@angular/material/menu';
import { MatDividerModule } from '@angular/material/divider';
import { AuthService, User } from '../core/auth/auth.service';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';

@Component({
  selector: 'app-layout',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive, MatButtonModule, MatIconModule, MatMenuModule, MatDividerModule],
  template: `
    <div class="app-layout">
      <header class="app-header">
        <nav class="nav">
          <a mat-button routerLink="/dashboard" routerLinkActive="active">Dashboard</a>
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
  private http = inject(HttpClient);
  private _isAdmin = signal(false);
  readonly isAdmin = computed(() => this._isAdmin());
  readonly devMockAdmin = environment.devMockAdmin;
  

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
    }
  }
}