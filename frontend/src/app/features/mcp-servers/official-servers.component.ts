import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatChipsModule } from '@angular/material/chips';
import { MatTabsModule } from '@angular/material/tabs';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatBadgeModule } from '@angular/material/badge';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { Observable, BehaviorSubject, combineLatest, startWith, map } from 'rxjs';

import { McpServerService } from '../../core/services/mcp-server.service';
import { OfficialServerRegistry, OfficialServer, ServerCategory } from '../../core/models/mcp-server.types';
import { OfficialServerCardComponent } from './official-server-card.component';

@Component({
  selector: 'app-official-servers',
  standalone: true,
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatChipsModule,
    MatTabsModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatProgressSpinnerModule,
    MatBadgeModule,
    ReactiveFormsModule,
    OfficialServerCardComponent
  ],
  template: `
    <div class="official-servers-page">
      <div class="page-header">
        <h1>
          <mat-icon>store</mat-icon>
          Official MCP Servers
        </h1>
        <p>Discover and install official Model Context Protocol servers</p>
      </div>

      <div class="search-filters" *ngIf="!loading">
        <mat-form-field appearance="outline" class="search-field">
          <mat-label>Search servers</mat-label>
          <input matInput [formControl]="searchControl" placeholder="Search by name or description">
          <mat-icon matSuffix>search</mat-icon>
        </mat-form-field>

        <mat-form-field appearance="outline">
          <mat-label>Filter by category</mat-label>
          <mat-select [formControl]="categoryControl">
            <mat-option value="">All Categories</mat-option>
            <mat-option *ngFor="let category of categories | keyvalue" [value]="category.key">
              {{category.value.display_name}}
            </mat-option>
          </mat-select>
        </mat-form-field>

        <mat-form-field appearance="outline">
          <mat-label>Installation method</mat-label>
          <mat-select [formControl]="methodControl">
            <mat-option value="">All Methods</mat-option>
            <mat-option value="npm">NPM Package</mat-option>
            <mat-option value="docker">Docker</mat-option>
            <mat-option value="remote">Remote</mat-option>
          </mat-select>
        </mat-form-field>

        <button mat-raised-button color="primary" (click)="syncOfficialServers()">
          <mat-icon>sync</mat-icon>
          Sync Registry
        </button>
      </div>

      <div class="loading-container" *ngIf="loading">
        <mat-spinner diameter="50"></mat-spinner>
        <p>Loading official servers...</p>
      </div>

      <div class="categories-tabs" *ngIf="!loading && categories">
        <mat-tab-group>
          <mat-tab label="All Servers">
            <div class="servers-grid">
              <div *ngFor="let server of filteredServers$ | async" class="server-card">
                <app-official-server-card 
                  [server]="server" 
                  (install)="installServer($event)"
                  (viewDetails)="viewServerDetails($event)">
                </app-official-server-card>
              </div>
            </div>
          </mat-tab>

          <mat-tab *ngFor="let category of categories | keyvalue" 
                   [label]="category.value.display_name">
            <div class="category-header">
              <mat-icon>{{getCategoryIcon(category.value.icon)}}</mat-icon>
              <div>
                <h3>{{category.value.display_name}}</h3>
                <p>{{category.value.description}}</p>
              </div>
            </div>
            
            <div class="servers-grid">
              <div *ngFor="let server of getServersByCategory(category.key)" class="server-card">
                <app-official-server-card 
                  [server]="server" 
                  (install)="installServer($event)"
                  (viewDetails)="viewServerDetails($event)">
                </app-official-server-card>
              </div>
            </div>
          </mat-tab>
        </mat-tab-group>
      </div>

      <div class="recommendations-section" *ngIf="!loading">
        <h2>
          <mat-icon>lightbulb</mat-icon>
          Recommended for You
        </h2>
        <div class="servers-grid">
          <div *ngFor="let server of recommendations" class="server-card">
            <app-official-server-card 
              [server]="server" 
              [recommended]="true"
              (install)="installServer($event)"
              (viewDetails)="viewServerDetails($event)">
            </app-official-server-card>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .official-servers-page {
      padding: 24px;
      max-width: 1400px;
      margin: 0 auto;
    }

    .page-header {
      text-align: center;
      margin-bottom: 32px;
    }

    .page-header h1 {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      margin: 0 0 8px 0;
      color: #1976d2;
    }

    .page-header p {
      color: #666;
      font-size: 16px;
    }

    .search-filters {
      display: flex;
      gap: 16px;
      margin-bottom: 24px;
      align-items: center;
      flex-wrap: wrap;
    }

    .search-field {
      flex: 1;
      min-width: 300px;
    }

    .loading-container {
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 48px;
    }

    .loading-container p {
      margin-top: 16px;
      color: #666;
    }

    .category-header {
      display: flex;
      align-items: center;
      gap: 16px;
      margin: 24px 0;
      padding: 16px;
      background: #f5f5f5;
      border-radius: 8px;
    }

    .category-header mat-icon {
      font-size: 32px;
      width: 32px;
      height: 32px;
      color: #1976d2;
    }

    .category-header h3 {
      margin: 0;
      color: #333;
    }

    .category-header p {
      margin: 4px 0 0 0;
      color: #666;
    }

    .servers-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
      gap: 24px;
      margin-top: 24px;
    }

    .recommendations-section {
      margin-top: 48px;
    }

    .recommendations-section h2 {
      display: flex;
      align-items: center;
      gap: 8px;
      color: #1976d2;
      margin-bottom: 24px;
    }

    @media (max-width: 768px) {
      .search-filters {
        flex-direction: column;
        align-items: stretch;
      }

      .search-field {
        min-width: auto;
      }

      .servers-grid {
        grid-template-columns: 1fr;
      }
    }
  `]
})
export class OfficialServersPage implements OnInit {
  private mcpService = inject(McpServerService);

  loading = true;
  registry: OfficialServerRegistry | null = null;
  categories: Record<string, ServerCategory> = {};
  servers: Record<string, OfficialServer> = {};
  recommendations: OfficialServer[] = [];

  // Form controls
  searchControl = new FormControl('');
  categoryControl = new FormControl('');
  methodControl = new FormControl('');

  // Filtered servers observable
  filteredServers$: Observable<OfficialServer[]>;

  constructor() {
    // Setup filtered servers observable
    this.filteredServers$ = combineLatest([
      this.searchControl.valueChanges.pipe(startWith('')),
      this.categoryControl.valueChanges.pipe(startWith('')),
      this.methodControl.valueChanges.pipe(startWith(''))
    ]).pipe(
      map(([search, category, method]) => this.filterServers(search || '', category || '', method || ''))
    );
  }

  ngOnInit(): void {
    this.loadOfficialServers();
    this.loadRecommendations();
  }

  private loadOfficialServers(): void {
    this.mcpService.getOfficialServersRegistry().subscribe({
      next: (registry) => {
        this.registry = registry;
        this.categories = registry.categories;
        this.servers = registry.official_servers;
        this.loading = false;
      },
      error: (error) => {
        console.error('Failed to load official servers:', error);
        this.loading = false;
      }
    });
  }

  private loadRecommendations(): void {
    this.mcpService.getServerRecommendations().subscribe({
      next: (recommendations) => {
        this.recommendations = recommendations;
      },
      error: (error) => {
        console.error('Failed to load recommendations:', error);
      }
    });
  }

  private filterServers(search: string, category: string, method: string): OfficialServer[] {
    if (!this.servers) return [];

    return Object.values(this.servers).filter(server => {
      const matchesSearch = !search || 
        server.name.toLowerCase().includes(search.toLowerCase()) ||
        server.description.toLowerCase().includes(search.toLowerCase());
      
      const matchesCategory = !category || server.category === category;
      
      const matchesMethod = !method || server.installation.method === method;

      return matchesSearch && matchesCategory && matchesMethod;
    });
  }

  getServersByCategory(categoryKey: string): OfficialServer[] {
    if (!this.servers) return [];
    return Object.values(this.servers).filter(server => server.category === categoryKey);
  }

  getCategoryIcon(iconName: string): string {
    const iconMap: Record<string, string> = {
      'message-square': 'message',
      'database': 'storage',
      'file': 'folder',
      'knowledge': 'psychology',
      'api': 'api',
      'monitoring': 'monitoring'
    };
    return iconMap[iconName] || iconName;
  }

  syncOfficialServers(): void {
    this.loading = true;
    this.mcpService.syncOfficialServers().subscribe({
      next: () => {
        this.loadOfficialServers();
      },
      error: (error) => {
        console.error('Failed to sync official servers:', error);
        this.loading = false;
      }
    });
  }

  installServer(serverName: string): void {
    console.log('Installing server:', serverName);
    this.mcpService.installOfficialServer(serverName).subscribe({
      next: (result) => {
        console.log('Installation started:', result);
        // TODO: Show installation wizard/progress
      },
      error: (error) => {
        console.error('Installation failed:', error);
        // TODO: Show error message
      }
    });
  }

  viewServerDetails(serverName: string): void {
    console.log('Viewing details for:', serverName);
    // TODO: Open server details dialog/page
  }
}