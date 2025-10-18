import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatCardModule } from '@angular/material/card';
import { MatMenuModule } from '@angular/material/menu';
import { MatDividerModule } from '@angular/material/divider';
import { AuthService, User } from '../../core/auth/auth.service';
import { Observable } from 'rxjs';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink,
    MatToolbarModule,
    MatButtonModule,
    MatIconModule,
    MatCardModule,
    MatMenuModule,
    MatDividerModule
  ],
  template: `
    <mat-toolbar color="primary">
      <span>OpenMcpUI Dashboard</span>
      <span class="spacer"></span>
      
      <div *ngIf="user$ | async as user">
        <button mat-button [matMenuTriggerFor]="userMenu">
          <mat-icon>account_circle</mat-icon>
          {{user.name}}
        </button>
        <mat-menu #userMenu="matMenu">
          <button mat-menu-item disabled>
            <mat-icon>email</mat-icon>
            {{user.email}}
          </button>
          <mat-divider></mat-divider>
          <button mat-menu-item *ngFor="let group of user.groups">
            <mat-icon>group</mat-icon>
            {{group}}
          </button>
          <mat-divider></mat-divider>
          <button mat-menu-item (click)="logout()">
            <mat-icon>logout</mat-icon>
            Logout
          </button>
        </mat-menu>
      </div>
    </mat-toolbar>

    <div class="dashboard-content">
      <div class="welcome-section">
        <h1>Welcome to OpenMcpUI</h1>
        <ng-container *ngIf="user$ | async as user; else loadingUser">
          <p>Hello {{user.name}}, you are successfully authenticated!</p>
        </ng-container>
        <ng-template #loadingUser>
          <p>Loading your profile…</p>
        </ng-template>
      </div>

      <!-- Admin quick links -->
      <mat-card class="info-card" *ngIf="(user$ | async)?.groups?.includes('Administrators')">
        <mat-card-header>
          <mat-card-title>
            <mat-icon>admin_panel_settings</mat-icon>
            Admin Quick Links
          </mat-card-title>
        </mat-card-header>
        <mat-card-content>
          <div class="feature-links">
            <a mat-raised-button color="primary" routerLink="/admin/servers">
              <mat-icon>dns</mat-icon>
              Servers
            </a>
            <a mat-raised-button color="accent" routerLink="/admin/install">
              <mat-icon>construction</mat-icon>
              Install
            </a>
            <a mat-raised-button color="warn" routerLink="/admin/create">
              <mat-icon>add_box</mat-icon>
              Create
            </a>
          </div>
        </mat-card-content>
      </mat-card>

      <div class="cards-container">
        <mat-card class="info-card">
          <mat-card-header>
            <mat-card-title>
              <mat-icon>security</mat-icon>
              Authentication Status
            </mat-card-title>
          </mat-card-header>
          <mat-card-content>
            <p><strong>Status:</strong> <span class="status-active">Authenticated</span></p>
            <p *ngIf="user$ | async as user">
              <strong>User ID:</strong> {{user.id}}
            </p>
            <p *ngIf="user$ | async as user">
              <strong>Groups:</strong> {{user.groups.length > 0 ? user.groups.join(', ') : 'No groups assigned'}}
            </p>
          </mat-card-content>
        </mat-card>

        <mat-card class="info-card">
          <mat-card-header>
            <mat-card-title>
              <mat-icon>dashboard</mat-icon>
              Application Features
            </mat-card-title>
          </mat-card-header>
          <mat-card-content>
            <div class="feature-links">
              <a mat-raised-button color="primary" routerLink="/mcp-servers/official">
                <mat-icon>cloud_download</mat-icon>
                Official MCP Servers
              </a>
              
              <a mat-raised-button color="accent" routerLink="/mcp-servers/kafka-testing">
                <mat-icon>stream</mat-icon>
                Kafka Testing
              </a>
            </div>
            
            <p class="features-subtitle">Core Features:</p>
            <ul>
              <li>Azure AD Integration</li>
              <li>Basic Authentication</li>
              <li>Group-based Authorization</li>
              <li>OAuth 2.0 Support</li>
              <li>MCP Server Management</li>
              <li>Kafka KRaft Testing</li>
            </ul>
          </mat-card-content>
        </mat-card>

        <mat-card class="info-card">
          <mat-card-header>
            <mat-card-title>
              <mat-icon>build</mat-icon>
              Technical Stack
            </mat-card-title>
          </mat-card-header>
          <mat-card-content>
            <ul>
              <li>Angular 20+ (Standalone Components)</li>
              <li>Angular Material</li>
              <li>Microsoft Authentication Library (MSAL)</li>
              <li>TypeScript</li>
              <li>SCSS</li>
            </ul>
          </mat-card-content>
        </mat-card>
      </div>
    </div>
  `,
  styles: [`
    .spacer {
      flex: 1 1 auto;
    }
    
    .dashboard-content {
      padding: 24px;
      max-width: 1200px;
      margin: 0 auto;
    }
    
    .welcome-section {
      text-align: center;
      margin-bottom: 32px;
    }
    
    .welcome-section h1 {
      color: #1976d2;
      margin-bottom: 16px;
    }
    
    .cards-container {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 24px;
    }
    
    .info-card {
      height: fit-content;
    }
    
    .info-card mat-card-title {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    
    .status-active {
      color: #4caf50;
      font-weight: 500;
    }
    
    ul {
      margin: 0;
      padding-left: 20px;
    }
    
    li {
      margin-bottom: 8px;
    }

    .feature-links {
      display: flex;
      gap: 16px;
      margin-bottom: 24px;
      flex-wrap: wrap;
    }

    .feature-links a {
      text-decoration: none;
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .features-subtitle {
      font-weight: 500;
      margin-bottom: 12px;
      color: #666;
    }

    @media (max-width: 600px) {
      .feature-links {
        flex-direction: column;
      }
      
      .feature-links a {
        width: 100%;
      }
    }
  `]
})
export class DashboardComponent implements OnInit {
  private authService = inject(AuthService);
  
  user$: Observable<User | null> = this.authService.user$;

  ngOnInit(): void {
    this.authService.setLoginDisplay();
  }

  logout(): void {
    this.authService.logout();
  }
}