import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatChipsModule } from '@angular/material/chips';
import { MatBadgeModule } from '@angular/material/badge';
import { MatTooltipModule } from '@angular/material/tooltip';
import { OfficialServer } from '../../core/models/mcp-server.types';

@Component({
  selector: 'app-official-server-card',
  standalone: true,
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatChipsModule,
    MatBadgeModule,
    MatTooltipModule
  ],
  template: `
    <mat-card class="server-card" [class.recommended]="recommended">
      <mat-card-header>
        <mat-card-title class="server-title">
          <div class="title-content">
            <span>{{server.name}}</span>
            <div class="badges">
              <mat-chip *ngIf="server.status === 'official'" color="primary" class="official-badge">
                <mat-icon>verified</mat-icon>
                Official
              </mat-chip>
              <mat-chip *ngIf="recommended" color="accent" class="recommended-badge">
                <mat-icon>star</mat-icon>
                Recommended
              </mat-chip>
            </div>
          </div>
        </mat-card-title>
        <mat-card-subtitle>{{server.description}}</mat-card-subtitle>
      </mat-card-header>

      <mat-card-content>
        <div class="server-info">
          <div class="info-row">
            <mat-icon>category</mat-icon>
            <span>{{getCategoryDisplayName(server.category)}}</span>
          </div>
          
          <div class="info-row">
            <mat-icon>{{getInstallationIcon(server.installation.method)}}</mat-icon>
            <span>{{getInstallationMethodName(server.installation.method)}}</span>
          </div>

          <div class="info-row" *ngIf="server.installation.package">
            <mat-icon>package_2</mat-icon>
            <span class="package-name">{{server.installation.package}}</span>
          </div>
        </div>

        <div class="capabilities" *ngIf="server.capabilities.length > 0">
          <h4>Capabilities</h4>
          <div class="capability-chips">
            <mat-chip 
              *ngFor="let capability of server.capabilities.slice(0, 3)" 
              class="capability-chip">
              {{formatCapability(capability)}}
            </mat-chip>
            <mat-chip 
              *ngIf="server.capabilities.length > 3" 
              class="more-capabilities"
              matTooltip="{{getMoreCapabilitiesTooltip()}}">
              +{{server.capabilities.length - 3}} more
            </mat-chip>
          </div>
        </div>

        <div class="requirements" *ngIf="server.configuration.required_env.length > 0">
          <h4>Required Configuration</h4>
          <div class="requirement-list">
            <div *ngFor="let req of server.configuration.required_env.slice(0, 2)" class="requirement-item">
              <mat-icon class="requirement-icon">settings</mat-icon>
              <span>{{req}}</span>
            </div>
            <div *ngIf="server.configuration.required_env.length > 2" class="more-requirements">
              <mat-icon>more_horiz</mat-icon>
              <span>+{{server.configuration.required_env.length - 2}} more required</span>
            </div>
          </div>
        </div>
      </mat-card-content>

      <mat-card-actions align="end">
        <button mat-button (click)="onViewDetails()" color="primary">
          <mat-icon>info</mat-icon>
          Details
        </button>
        <button mat-raised-button (click)="onInstall()" color="primary">
          <mat-icon>download</mat-icon>
          Install
        </button>
      </mat-card-actions>
    </mat-card>
  `,
  styles: [`
    .server-card {
      height: 100%;
      display: flex;
      flex-direction: column;
      transition: transform 0.2s, box-shadow 0.2s;
      position: relative;
    }

    .server-card:hover {
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }

    .server-card.recommended {
      border: 2px solid #ff9800;
    }

    .server-card.recommended::before {
      content: '';
      position: absolute;
      top: -1px;
      right: -1px;
      width: 0;
      height: 0;
      border-left: 20px solid transparent;
      border-top: 20px solid #ff9800;
    }

    .server-title .title-content {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }

    .badges {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }

    .official-badge {
      font-size: 12px;
      height: 24px;
    }

    .official-badge mat-icon {
      font-size: 16px;
      width: 16px;
      height: 16px;
    }

    .recommended-badge {
      font-size: 12px;
      height: 24px;
    }

    .recommended-badge mat-icon {
      font-size: 16px;
      width: 16px;
      height: 16px;
    }

    mat-card-content {
      flex: 1;
      padding-top: 16px;
    }

    .server-info {
      margin-bottom: 16px;
    }

    .info-row {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;
    }

    .info-row mat-icon {
      font-size: 18px;
      width: 18px;
      height: 18px;
      color: #666;
    }

    .package-name {
      font-family: 'Courier New', monospace;
      background: #f5f5f5;
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 12px;
    }

    .capabilities, .requirements {
      margin-top: 16px;
    }

    .capabilities h4, .requirements h4 {
      margin: 0 0 8px 0;
      font-size: 14px;
      color: #333;
      font-weight: 500;
    }

    .capability-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
    }

    .capability-chip {
      font-size: 11px;
      height: 20px;
      background: #e3f2fd;
      color: #1976d2;
    }

    .more-capabilities {
      font-size: 11px;
      height: 20px;
      background: #f5f5f5;
      color: #666;
    }

    .requirement-list {
      font-size: 12px;
    }

    .requirement-item {
      display: flex;
      align-items: center;
      gap: 6px;
      margin-bottom: 4px;
      color: #666;
    }

    .requirement-icon {
      font-size: 14px !important;
      width: 14px !important;
      height: 14px !important;
    }

    .more-requirements {
      display: flex;
      align-items: center;
      gap: 6px;
      color: #999;
      font-style: italic;
    }

    mat-card-actions {
      padding: 8px 16px 16px 16px;
      margin: 0;
    }

    mat-card-actions button {
      margin-left: 8px;
    }
  `]
})
export class OfficialServerCardComponent {
  @Input() server!: OfficialServer;
  @Input() recommended = false;
  // Parent should pass the registry key via (install) binding context; we also support optional key input
  @Input() serverKey?: string;
  @Output() install = new EventEmitter<string>();
  @Output() viewDetails = new EventEmitter<string>();

  getCategoryDisplayName(category: string): string {
    const categoryMap: Record<string, string> = {
      'messaging': 'Messaging & Streaming',
      'database': 'Database',
      'filesystem': 'File System',
      'knowledge': 'Knowledge Base',
      'knowledge_management': 'Knowledge Management',
      'api': 'API Integration',
      'monitoring': 'Monitoring & Metrics'
    };
    return categoryMap[category] || category;
  }

  getInstallationIcon(method: string): string {
    const iconMap: Record<string, string> = {
      'npm': 'package_2',
      'docker': 'container_registry',
      'remote': 'cloud_download'
    };
    return iconMap[method] || 'download';
  }

  getInstallationMethodName(method: string): string {
    const nameMap: Record<string, string> = {
      'npm': 'NPM Package',
      'docker': 'Docker Image',
      'remote': 'Remote Server'
    };
    return nameMap[method] || method;
  }

  formatCapability(capability: string): string {
    return capability
      .split('_')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  }

  getMoreCapabilitiesTooltip(): string {
    const remainingCapabilities = this.server.capabilities.slice(3);
    return remainingCapabilities
      .map(cap => this.formatCapability(cap))
      .join(', ');
  }

  onInstall(): void {
    // Prefer machine key when available; fallback to a derived key from name
    const key = this.serverKey || this.deriveKeyFromServer(this.server);
    this.install.emit(key);
  }

  onViewDetails(): void {
    const key = this.serverKey || this.deriveKeyFromServer(this.server);
    this.viewDetails.emit(key);
  }

  private deriveKeyFromServer(s: OfficialServer): string {
    // Try to infer from installation package or repository, else kebab-case the name
    if (s.installation?.package) return s.installation.package.split('/').pop() || s.installation.package;
    if (s.repository) {
      const m = s.repository.match(/([\w-]+)(?:\.git)?$/);
      if (m) return m[1];
    }
    return s.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
  }
}