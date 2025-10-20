import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { McpServerService } from '../../core/services/mcp-server.service';
import { McpServer } from '../../core/models/mcp-server.types';
import { AuthService } from '../../core/auth/auth.service';

@Component({
  selector: 'app-overview',
  standalone: true,
  imports: [CommonModule, MatButtonModule, MatIconModule, MatSnackBarModule],
  template: `
    <div class="overview-page">
      <h2>MCP Server Overview</h2>
      <p>
        Here you can see all MCP servers registered in OpenMcpHub. You do not need admin rights to view the list.
      </p>
      <div class="setup-guide">
        <h3>Setup Guide</h3>
        <ol>
          <li>Go to <b>Admin &rarr; Servers</b> to add or edit MCP servers.</li>
          <li>Fill in name, type, and configuration (e.g. <code>mcp_command</code> for stdio or <code>websocket_url</code> for remote MCP).</li>
          <li>Save the server. It will appear here and in the admin overview.</li>
          <li>Use the <b>Export LM Studio MCP config</b> endpoint (<code>/api/v1/clients/lmstudio/mcp-config</code>) to generate a JSON for LM Studio.</li>
        </ol>
        <p>You can now use LM Studio or other MCP clients to connect directly to the MCP servers you have registered.</p>
        <p class="hub-notes"><strong>Connecting via OpenMcpHub gateway (recommended):</strong>
          The hub can proxy WebSocket MCP servers so clients can connect through the hub instead of reaching servers directly.
          For protected hubs you can authenticate in one of two ways:
        </p>
        <ul>
          <li><strong>Bearer token</strong> (recommended): obtain a token via <code>POST /api/v1/auth/login</code> (returns <code>token</code> like <code>local:you@example.com</code>) and add <code>Authorization: Bearer &lt;token&gt;</code> to your WebSocket client or test commands.</li>
          <li><strong>API key</strong> (convenience): send the key in a header (recommended): <code>X-Api-Key: YOUR_KEY</code>. Avoid query-string API keys as they can be logged or leaked.</li>
        </ul>
      </div>
      <div class="server-list">
        <h3>Registered MCP Servers</h3>
        <table *ngIf="servers().length; else noServers">
          <thead>
            <tr>
              <th>Name</th>
              <th>Type</th>
              <th>Status</th>
              <th>Endpoint/Command</th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let s of servers()">
              <td>{{ s.name }}</td>
              <td>{{ s.server_type }}</td>
              <td>{{ s.status }}</td>
              <td>
                <ng-container *ngIf="s.configuration?.['websocket_url']; else cmd">
                  <code>{{ s.configuration['websocket_url'] }}</code>
                </ng-container>
                <ng-template #cmd>
                  <code>{{ s.configuration['mcp_command'] || '-' }}</code>
                  <span *ngIf="s.configuration?.['mcp_args']?.length"> {{ s.configuration['mcp_args']?.join(' ') }}</span>
                </ng-template>
              </td>
              <td *ngIf="s.configuration?.['websocket_url']">
                <button mat-icon-button color="primary" (click)="copyHubUrl(s.id)" title="Copy hub WebSocket URL (with server_id)">
                  <mat-icon>link</mat-icon>
                </button>
                <button mat-icon-button color="accent" (click)="copyAuthHeader(s.id)" title="Copy sample Authorization header">
                  <mat-icon>badge</mat-icon>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
        <ng-template #noServers>
          <p>No MCP servers are registered yet.</p>
        </ng-template>
      </div>
    </div>
  `,
  styles: [`
    .overview-page { max-width: 900px; margin: 24px auto; padding: 0 16px; }
    .setup-guide { background: #f8f9fa; border-radius: 8px; padding: 16px; margin-bottom: 24px; }
    .server-list table { width: 100%; border-collapse: collapse; margin-top: 16px; }
    .server-list th, .server-list td { border: 1px solid #ddd; padding: 8px; }
    .server-list th { background: #f0f0f0; }
    code { background: #eee; padding: 2px 6px; border-radius: 4px; }
  `]
})
export class OverviewComponent implements OnInit {
  readonly servers = signal<McpServer[]>([]);
  constructor(
    private svc: McpServerService,
    private auth: AuthService,
    private snack: MatSnackBar
  ) {}
  ngOnInit() {
    this.svc.getServers().subscribe(list => this.servers.set(list || []));
  }

  copyHubUrl(serverId: number) {
    // Build a websocket URL to the hub gateway that will proxy directly to the server
    try {
      const loc = window.location;
      const base = `${loc.protocol === 'https:' ? 'wss' : 'ws'}://${loc.hostname}${loc.port ? ':' + loc.port : ''}`;
      const url = `${base}/api/v1/mcp/gateway?server_id=${serverId}`;
      const copy = async (text: string) => {
        try {
          await navigator.clipboard.writeText(text);
          this.snack.open('Hub URL copied to clipboard', 'OK', { duration: 2500 });
        } catch {
          // fallback
          const ta = document.createElement('textarea');
          ta.value = text;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand('copy');
          document.body.removeChild(ta);
          this.snack.open('Hub URL copied to clipboard', 'OK', { duration: 2500 });
        }
      };
      copy(url);
    } catch (e) {
      this.snack.open('Failed to build hub URL', 'OK', { duration: 2500 });
    }
  }

  copyAuthHeader(serverId: number) {
    try {
  // Prefer the real logged-in token from AuthService
  const token = this.auth.getToken() || '';
  const header = `Authorization: Bearer ${token || 'REPLACE_WITH_TOKEN'}`;
      const copy = async (text: string) => {
        try {
          await navigator.clipboard.writeText(text);
          this.snack.open('Authorization header copied to clipboard', 'OK', { duration: 2500 });
        } catch {
          const ta = document.createElement('textarea');
          ta.value = text;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand('copy');
          document.body.removeChild(ta);
          this.snack.open('Authorization header copied to clipboard', 'OK', { duration: 2500 });
        }
      };
      copy(header);
    } catch (e) {
      this.snack.open('Failed to copy Authorization header', 'OK', { duration: 2500 });
    }
  }
}
