import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { FormsModule } from '@angular/forms';
import { McpServerService } from '../../core/services/mcp-server.service';
import { McpServer } from '../../core/models/mcp-server.types';
import { ClientContextService } from '../../core/services/client-context.service';
import { Router } from '@angular/router';

@Component({
  selector: 'app-client-select',
  standalone: true,
  imports: [CommonModule, FormsModule, MatCardModule, MatButtonModule, MatIconModule, MatFormFieldModule, MatSelectModule],
  template: `
    <div class="client-select">
      <h2>Select an MCP Server</h2>

      <mat-form-field appearance="outline" class="full">
        <mat-label>Server</mat-label>
        <mat-select [(ngModel)]="selectedServerId" placeholder="Choose a server">
          <mat-option *ngFor="let s of servers()" [value]="s.id">
            {{ s.name }} ({{ s.server_type }})
          </mat-option>
        </mat-select>
      </mat-form-field>

      <div class="actions">
        <button mat-raised-button color="primary" [disabled]="!selectedServerId" (click)="confirm()">
          <mat-icon>play_circle</mat-icon>
          Continue
        </button>
      </div>
    </div>
  `,
  styles: [`
    .client-select { max-width: 600px; margin: 24px auto; padding: 0 16px; }
    .full { width: 100%; }
    .actions { margin-top: 16px; display: flex; gap: 12px; }
  `]
})
export class ClientSelectComponent implements OnInit {
  private svc = inject(McpServerService);
  private ctx = inject(ClientContextService);
  private router = inject(Router);
  readonly servers = signal<McpServer[]>([]);
  readonly selectedId = computed(() => this.ctx.selectedServer()?.id ?? null);
  selectedServerId: number | null = null;

  ngOnInit(): void {
    this.svc.getServers().subscribe(list => {
      this.servers.set(list);
      // Preselect current if any
      const currentId = this.selectedId();
      if (currentId) this.selectedServerId = currentId;
    });
  }

  confirm() {
    const s = this.servers().find(x => x.id === this.selectedServerId!);
    if (!s) return;
    this.ctx.setSelected(s);
    this.router.navigate(['/client/console']);
  }
}
