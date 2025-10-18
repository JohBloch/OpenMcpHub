import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatListModule } from '@angular/material/list';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { RouterLink } from '@angular/router';

import { McpServerService } from '../../core/services/mcp-server.service';
import { McpServer } from '../../core/models/mcp-server.types';
import { ServerInstallationWizardComponent } from './server-installation-wizard.component';

@Component({
  selector: 'app-server-installation-page',
  standalone: true,
  imports: [
    CommonModule,
    RouterLink,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatListModule,
    MatDialogModule
  ],
  template: `
    <div class="install-page">
      <h2>
        <mat-icon>construction</mat-icon>
        Server Installation
      </h2>

      <p class="subtitle">
        Pick a server to install or configure. This opens a step-by-step wizard with prerequisites, configuration, and validation.
      </p>

      <div class="cards">
        <mat-card class="option-card">
          <mat-card-header>
            <mat-card-title>
              <mat-icon>dns</mat-icon>
              Existing Servers
            </mat-card-title>
          </mat-card-header>
          <mat-card-content>
            <p>Servers you’ve already defined in the hub.</p>

            <div *ngIf="servers().length === 0" class="empty">
              <p>No servers found yet.</p>
              <a mat-stroked-button color="primary" routerLink="/admin/create">
                <mat-icon>add_box</mat-icon>
                Create a server
              </a>
            </div>

            <mat-nav-list *ngIf="servers().length > 0">
              <a mat-list-item *ngFor="let s of servers()" (click)="openWizard(s)">
                <mat-icon matListItemIcon>play_circle</mat-icon>
                <div matListItemTitle>{{ s.name }}</div>
                <div matListItemLine>{{ s.server_type || 'custom' }} • {{ s.status || 'unknown' }}</div>
                <mat-icon matListItemMeta>chevron_right</mat-icon>
              </a>
            </mat-nav-list>
          </mat-card-content>
        </mat-card>

        <mat-card class="option-card">
          <mat-card-header>
            <mat-card-title>
              <mat-icon>cloud_download</mat-icon>
              Official MCP Servers
            </mat-card-title>
          </mat-card-header>
          <mat-card-content>
            <p>Browse curated servers and launch the installer from their details page.</p>
            <a mat-raised-button color="primary" routerLink="/mcp-servers/official">
              <mat-icon>open_in_new</mat-icon>
              Browse Official Servers
            </a>
          </mat-card-content>
        </mat-card>
      </div>
    </div>
  `,
  styles: [`
    .install-page { max-width: 1000px; margin: 16px auto; padding: 0 16px; }
    h2 { display: flex; align-items: center; gap: 8px; margin: 0 0 8px; }
    .subtitle { color: #666; margin: 0 0 16px; }
    .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
    .option-card mat-card-title { display: flex; align-items: center; gap: 8px; }
    .empty { display: flex; align-items: center; gap: 12px; }
  `]
})
export class ServerInstallationPageComponent implements OnInit {
  private svc = inject(McpServerService);
  private dialog = inject(MatDialog);

  readonly servers = signal<McpServer[]>([]);

  ngOnInit(): void {
    this.svc.getServers().subscribe((list) => this.servers.set(list || []));
  }

  openWizard(server: McpServer): void {
    this.dialog.open(ServerInstallationWizardComponent, {
      width: '900px',
      maxWidth: '95vw',
      data: { server }
    });
  }
}
