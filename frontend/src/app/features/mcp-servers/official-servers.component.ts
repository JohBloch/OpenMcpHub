import { Component, OnInit, inject, ChangeDetectorRef } from '@angular/core';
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
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { Observable, BehaviorSubject, combineLatest, startWith, map } from 'rxjs';

import { McpServerService } from '../../core/services/mcp-server.service';
import { OfficialServerRegistry, OfficialServer, ServerCategory } from '../../core/models/mcp-server.types';
import { OfficialServerCardComponent } from './official-server-card.component';
import { OfficialServerDetailsDialog } from './official-server-details.dialog';
import { DbInstallDialog } from './db-install.dialog';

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
    MatSnackBarModule,
    MatDialogModule,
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
            <mat-option value="manual">Manual</mat-option>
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
              <div *ngFor="let entry of filteredServers$ | async" class="server-card">
                <app-official-server-card 
                  [server]="entry.server" 
                  [serverKey]="entry.key"
                  (install)="installServer($event)"
                  (viewDetails)="viewServerDetails($event)">
                </app-official-server-card>
                <div class="actions" *ngIf="entry.server.category === 'database'">
                  <button mat-stroked-button color="primary" (click)="testConnection(entry.key)">
                    <mat-icon>link</mat-icon>
                    Test connection
                  </button>
                </div>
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
              <div *ngFor="let entry of getServersEntriesByCategory(category.key)" class="server-card">
                <app-official-server-card 
                  [server]="entry.server" 
                  [serverKey]="entry.key"
                  (install)="installServer($event)"
                  (viewDetails)="viewServerDetails($event)">
                </app-official-server-card>
                <div class="actions" *ngIf="entry.server.category === 'database'">
                  <button mat-stroked-button color="primary" (click)="testConnection(entry.key)">
                    <mat-icon>link</mat-icon>
                    Test connection
                  </button>
                </div>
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
              [serverKey]="findServerKey(server) || undefined"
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

    .actions { margin-top: 8px; display: flex; gap: 8px; }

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
  private cdr = inject(ChangeDetectorRef);
  private snackBar = inject(MatSnackBar);
  private dialog = inject(MatDialog);

  loading = true;
  registry: OfficialServerRegistry | null = null;
  categories: Record<string, ServerCategory> = {};
  servers: Record<string, OfficialServer> = {};
  // Flattened entries for easier iteration and to retain keys for install calls
  private serversEntries: { key: string; server: OfficialServer }[] = [];
  private serversEntries$ = new BehaviorSubject<{ key: string; server: OfficialServer }[]>([]);
  recommendations: OfficialServer[] = [];

  // Form controls
  searchControl = new FormControl('');
  categoryControl = new FormControl('');
  methodControl = new FormControl('');

  // Filtered servers observable (emit when entries or filters change)
  filteredServers$: Observable<{ key: string; server: OfficialServer }[]>;

  constructor() {
    // Setup filtered servers observable
    this.filteredServers$ = combineLatest([
      this.serversEntries$,
      this.searchControl.valueChanges.pipe(startWith('')),
      this.categoryControl.valueChanges.pipe(startWith('')),
      this.methodControl.valueChanges.pipe(startWith(''))
    ]).pipe(
      map(([entries, search, category, method]) => 
        this.filterServers(entries, search || '', category || '', method || '')
      )
    );
  }

  findServerKey(server: OfficialServer): string | null {
    // Try to find the matching entry key by strict reference, name, or installation package
    const byRef = this.serversEntries.find(e => e.server === server);
    if (byRef) return byRef.key;
    const byName = this.serversEntries.find(e => e.server.name === server.name);
    if (byName) return byName.key;
    if (server.installation?.package) {
      const byPkg = this.serversEntries.find(e => e.server.installation?.package === server.installation.package);
      if (byPkg) return byPkg.key;
    }
    return null;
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
        // Merge official and community servers so both show in the overview
        const merged: Record<string, OfficialServer> = {
          ...(registry.official_servers || {}),
          ...(registry.community_servers || {}),
        };
        this.servers = merged;
        // Build entries and notify observers so the list updates immediately
        this.serversEntries = Object.entries(this.servers).map(([key, server]) => ({ key, server }));
        this.serversEntries$.next(this.serversEntries);
        this.loading = false;
        // Force change detection in zoneless mode so the UI updates immediately
        try { this.cdr.detectChanges(); } catch {}
      },
      error: (error) => {
        console.error('Failed to load official servers:', error);
        this.loading = false;
        try { this.cdr.detectChanges(); } catch {}
      }
    });
  }

  private loadRecommendations(): void {
    this.mcpService.getServerRecommendations().subscribe({
      next: (recommendations) => {
        this.recommendations = recommendations;
        try { this.cdr.detectChanges(); } catch {}
      },
      error: (error) => {
        console.error('Failed to load recommendations:', error);
      }
    });
  }

  private filterServers(
    entries: { key: string; server: OfficialServer }[],
    search: string,
    category: string,
    method: string
  ): { key: string; server: OfficialServer }[] {
    if (!entries) return [];

    return entries.filter(({ server }) => {
      const matchesSearch = !search || 
        server.name.toLowerCase().includes(search.toLowerCase()) ||
        server.description.toLowerCase().includes(search.toLowerCase());
      
      const matchesCategory = !category || server.category === category;
      
      const matchesMethod = !method || server.installation.method === method;

      return matchesSearch && matchesCategory && matchesMethod;
    });
  }

  getServersEntriesByCategory(categoryKey: string): { key: string; server: OfficialServer }[] {
    if (!this.serversEntries) return [];
    return this.serversEntries.filter(({ server }) => server.category === categoryKey);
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
        try { this.cdr.detectChanges(); } catch {}
      }
    });
  }

  private resolveServerKey(input: string): string | null {
    // If the input is an exact key, use it
    if (this.servers[input]) return input;
    // Try by name (case-insensitive)
    const byName = this.serversEntries.find(e => e.server.name.toLowerCase() === input.toLowerCase());
    if (byName) return byName.key;
    // Try by installation package tail
    const byPkg = this.serversEntries.find(e => e.server.installation?.package && (
      e.server.installation.package === input ||
      e.server.installation.package.split('/').pop() === input
    ));
    if (byPkg) return byPkg.key;
    return null;
  }

  installServer(serverKeyOrName: string): void {
    const key = this.resolveServerKey(serverKeyOrName) || serverKeyOrName;
    const entry = this.serversEntries.find(e => e.key === key);
    const isDb = entry?.server?.category === 'database';
    if (isDb) {
      const displayName = entry?.server?.name || key;
      const example = key.includes('mssql')
        ? 'mssql+pyodbc://user:pass@host:1433/db?driver=ODBC+Driver+17+for+SQL+Server'
        : key.includes('oracle')
          ? 'oracle+cx_oracle://user:pass@host:1521/ORCLPDB1'
          : 'postgresql+psycopg://user:pass@host:5432/db';
      const ref = this.dialog.open(DbInstallDialog, { width: '600px', data: { key, displayName, example } });
      ref.afterClosed().subscribe(form => {
        if (!form) return;
        const payload = { name: form.name, configuration: { connection_string: form.connection_string } };
        this.mcpService.installOfficialServer(key, payload).subscribe({
          next: () => {
            this.snackBar.open(`Installed '${form.name}'`, 'OK', { duration: 3000 });
            // auto test connection after install
            this.testConnection(key, form.name, form.connection_string);
          },
          error: (err) => {
            console.error('Installation failed:', err);
            this.snackBar.open(`Installation failed for '${form.name}'`, 'Dismiss', { duration: 4000 });
          }
        });
      });
    } else {
      // Default behavior for non-database servers
      this.mcpService.installOfficialServer(key).subscribe({
        next: () => this.snackBar.open(`Installation started for '${key}'`, 'OK', { duration: 3000 }),
        error: (err) => {
          console.error('Installation failed:', err);
          this.snackBar.open(`Installation failed for '${key}'`, 'Dismiss', { duration: 4000 });
        }
      });
    }
  }

  testConnection(serverKeyOrName: string, nameOpt?: string, connOpt?: string): void {
    const key = this.resolveServerKey(serverKeyOrName) || serverKeyOrName;
    const payload: any = {};
    if (nameOpt) payload.name = nameOpt;
    if (connOpt) payload.configuration = { connection_string: connOpt };
    this.mcpService.testOfficialServerConnection(key, payload).subscribe({
      next: (res) => {
        const prefix = nameOpt ? `${nameOpt}` : key;
        if (res?.ok) {
          this.snackBar.open(`Connection OK for ${prefix} (${res.db_type}) in ${res.duration_ms} ms`, 'OK', { duration: 3000 });
        } else {
          this.snackBar.open(`Connection FAILED for ${prefix}: ${res?.error || 'Unknown error'}`, 'Dismiss', { duration: 5000 });
        }
      },
      error: (err) => {
        console.error('Test connection error:', err);
        this.snackBar.open(`Test connection error for '${key}'`, 'Dismiss', { duration: 4000 });
      }
    });
  }

  viewServerDetails(serverKeyOrName: string): void {
    const key = this.resolveServerKey(serverKeyOrName) || serverKeyOrName;
    const entry = this.serversEntries.find(e => e.key === key);
    if (!entry) {
      this.snackBar.open(`Server details not found for '${key}'`, 'Dismiss', { duration: 3000 });
      return;
    }
    this.dialog.open(OfficialServerDetailsDialog, {
      width: '700px',
      data: { key, server: entry.server }
    });
  }
}