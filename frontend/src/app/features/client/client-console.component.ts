import { Component, inject, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { FormsModule } from '@angular/forms';
import { ClientContextService } from '../../core/services/client-context.service';
import { McpServerService } from '../../core/services/mcp-server.service';

@Component({
  selector: 'app-client-console',
  standalone: true,
  imports: [CommonModule, FormsModule, MatCardModule, MatButtonModule, MatIconModule, MatFormFieldModule, MatInputModule, MatSelectModule],
  template: `
    <div class="client-console">
      <h2>MCP Client</h2>
      <mat-card *ngIf="selected() as s; else chooseFirst">
        <mat-card-title>Connected to: {{ s.name }}</mat-card-title>
        <mat-card-content>
          <div>Type: {{ s.server_type }}</div>
          <div>Status: {{ s.status }}</div>
          <div class="schema-actions" *ngIf="s.server_type === 'database'">
            <button mat-stroked-button color="primary" (click)="refreshSchema(s)">
              <mat-icon>schema</mat-icon>
              Refresh schema
            </button>
          </div>
          <div class="db-query-panel" *ngIf="s.server_type === 'database'">
            <h3>SQL Query (read-only)</h3>
            <div class="db-grid">
              <mat-form-field class="full">
                <mat-label>SQL (SELECT / WITH ... SELECT)</mat-label>
                <textarea matInput rows="4" [(ngModel)]="sqlText" placeholder="SELECT * FROM contacts LIMIT 5"></textarea>
              </mat-form-field>
              <div class="actions">
                <button mat-raised-button color="primary" (click)="runQuery(s)">
                  <mat-icon>play_arrow</mat-icon>
                  Run query
                </button>
                <button mat-button (click)="clearResult()">Clear</button>
              </div>
            </div>
          </div>
          <div class="ask-panel">
            <h3>Ask</h3>
            <div class="ask-grid">
              <mat-form-field class="full">
                <mat-label>Your question</mat-label>
                <input matInput [(ngModel)]="askText" placeholder="Hvad er Oles email?" />
              </mat-form-field>
              <div class="actions">
                <button mat-raised-button color="primary" (click)="ask(s)">
                  <mat-icon>help</mat-icon>
                  Ask
                </button>
                <button mat-button (click)="clearAsk()">Clear</button>
              </div>
              <div class="result" *ngIf="askResult() as ar">
                <h4>Answer</h4>
                <pre>{{ ar | json }}</pre>
              </div>
            </div>
          </div>
          <div class="invoke-panel" *ngIf="s as server">
            <h3>Invoke</h3>
            <div class="invoke-grid">
              <mat-form-field>
                <mat-label>Action</mat-label>
                <mat-select [(ngModel)]="action">
                  <ng-container [ngSwitch]="server.server_type">
                    <ng-container *ngSwitchCase="'file'">
                      <mat-option value="list">list</mat-option>
                      <mat-option value="read">read</mat-option>
                    </ng-container>
                    <ng-container *ngSwitchCase="'filesystem'">
                      <mat-option value="list">list</mat-option>
                      <mat-option value="read">read</mat-option>
                    </ng-container>
                    <ng-container *ngSwitchCase="'api'">
                      <mat-option value="get">get</mat-option>
                      <mat-option value="post">post</mat-option>
                    </ng-container>
                    <ng-container *ngSwitchDefault>
                      <mat-option value="not-implemented">not-implemented</mat-option>
                    </ng-container>
                  </ng-container>
                </mat-select>
              </mat-form-field>

              <ng-container [ngSwitch]="server.server_type">
                <ng-container *ngSwitchCase="'file'">
                  <mat-form-field>
                    <mat-label>Path</mat-label>
                    <input matInput [(ngModel)]="path" placeholder="." />
                  </mat-form-field>
                </ng-container>
                <ng-container *ngSwitchCase="'filesystem'">
                  <mat-form-field>
                    <mat-label>Path</mat-label>
                    <input matInput [(ngModel)]="path" placeholder="." />
                  </mat-form-field>
                </ng-container>
                <ng-container *ngSwitchCase="'api'">
                  <mat-form-field>
                    <mat-label>Relative path</mat-label>
                    <input matInput [(ngModel)]="path" placeholder="/api/health" />
                  </mat-form-field>
                  <mat-form-field>
                    <mat-label>Body (JSON or text for POST)</mat-label>
                    <textarea matInput rows="3" [(ngModel)]="bodyText" placeholder='{"key":"value"}'></textarea>
                  </mat-form-field>
                </ng-container>
              </ng-container>

              <div class="actions">
                <button mat-raised-button color="primary" (click)="invoke(server)">
                  <mat-icon>send</mat-icon>
                  Invoke
                </button>
                <button mat-button (click)="clearResult()">Clear</button>
              </div>
            </div>

            <div class="result" *ngIf="result() as r">
              <h4>Result</h4>
              <pre>{{ r | json }}</pre>
            </div>
            <div class="error" *ngIf="error() as e">
              <h4>Error</h4>
              <pre>{{ e | json }}</pre>
            </div>
          </div>
        </mat-card-content>
        <mat-card-actions>
          <button mat-button color="warn" (click)="disconnect()"><mat-icon>logout</mat-icon>Disconnect</button>
        </mat-card-actions>
      </mat-card>
      <ng-template #chooseFirst>
        <p>No server selected. Go to "Client > Select" to choose one.</p>
      </ng-template>
    </div>
  `,
  styles: [`
    .client-console { max-width: 900px; margin: 16px auto; }
    .ask-panel { margin-top: 16px; }
    .ask-grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
    .db-query-panel { margin-top: 16px; }
    .db-grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
    .invoke-panel { margin-top: 16px; }
    .invoke-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    .schema-actions { margin: 8px 0 0 0; }
    .actions { grid-column: 1 / -1; display: flex; gap: 8px; align-items: center; }
    .result, .error { margin-top: 12px; background: #f7f7f7; padding: 8px; border-radius: 4px; }
    @media (max-width: 700px) { .invoke-grid { grid-template-columns: 1fr; } }
  `]
})
export class ClientConsoleComponent {
  private ctx = inject(ClientContextService);
  private api = inject(McpServerService);
  readonly selected = computed(() => this.ctx.selectedServer());

  // UI state
  action = 'list';
  path = '.';
  bodyText = '';
  sqlText = '';
  private _result = signal<any | null>(null);
  private _error = signal<any | null>(null);
  readonly result = computed(() => this._result());
  readonly error = computed(() => this._error());
  // Ask state
  askText = '';
  private _askResult = signal<any | null>(null);
  readonly askResult = computed(() => this._askResult());

  disconnect() { this.ctx.setSelected(null); }

  clearResult() { this._result.set(null); this._error.set(null); }

  clearAsk() { this._askResult.set(null); this.askText = ''; }

  refreshSchema(server: any) {
    if (!server || server.server_type !== 'database') return;
    this.api.refreshSchemaCatalog(server.name).subscribe({
      next: (res) => {
        this._result.set({ message: 'Schema refreshed', summary: res });
        this._error.set(null);
      },
      error: (err) => {
        this._error.set(err?.error || { message: 'Schema refresh failed' });
      }
    });
  }

  runQuery(server: any) {
    if (!server || server.server_type !== 'database') return;
    const sql = (this.sqlText || '').trim();
    if (!sql) {
      this._error.set({ message: 'Enter a SELECT statement to run' });
      return;
    }
    this._result.set(null); this._error.set(null);
    this.api.invoke(server.id, { action: 'query', args: { sql } }).subscribe({
      next: (res) => this._result.set(res),
      error: (err) => this._error.set(err?.error || { message: 'Query failed' })
    });
  }

  ask(server: any) {
    const q = (this.askText || '').trim();
    if (!q) return;
    const serverName = server?.name;
    this._askResult.set(null);
    this.api.ask(q, serverName).subscribe({
      next: (res) => this._askResult.set(res),
      error: (err) => this._askResult.set(err?.error || { message: 'Ask failed' })
    });
  }

  invoke(server: any) {
    if (!server) return;
    // Guard unsupported
    if (!['file','filesystem','api'].includes(server.server_type)) {
      this._error.set({ message: `Type '${server.server_type}' not implemented yet` });
      return;
    }
    const payload: any = { action: this.action, args: {} };
    if (server.server_type === 'file' || server.server_type === 'filesystem') {
      payload.args.path = this.path || '.';
    } else if (server.server_type === 'api') {
      payload.args.path = this.path || '';
      if (this.action === 'post') {
        // Try to parse JSON if looks like JSON; else send as text
        const t = (this.bodyText || '').trim();
        if (t.startsWith('{') || t.startsWith('[')) {
          try { payload.args.body = JSON.parse(t); } catch { payload.args.body = t; }
        } else {
          payload.args.body = t;
        }
      }
    }
    this._result.set(null); this._error.set(null);
    this.api.invoke(server.id, payload).subscribe({
      next: (res) => this._result.set(res),
      error: (err) => this._error.set(err?.error || { message: 'Invoke failed' })
    });
  }
}
