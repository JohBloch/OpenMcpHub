import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatTableModule } from '@angular/material/table';
import { MatButtonModule } from '@angular/material/button';
import { RouterLink } from '@angular/router';
import { McpServerService } from '../../core/services/mcp-server.service';
import { McpServer } from '../../core/models/mcp-server.types';

@Component({
  selector: 'app-admin-servers',
  standalone: true,
  imports: [CommonModule, MatTableModule, MatButtonModule, RouterLink],
  template: `
    <div class="admin-servers">
      <h2>Admin: Manage MCP Servers</h2>
      <table mat-table [dataSource]="servers()" class="mat-elevation-z1">
        <ng-container matColumnDef="name">
          <th mat-header-cell *matHeaderCellDef> Name </th>
          <td mat-cell *matCellDef="let s"> {{s.name}} </td>
        </ng-container>
        <ng-container matColumnDef="type">
          <th mat-header-cell *matHeaderCellDef> Type </th>
          <td mat-cell *matCellDef="let s"> {{s.server_type || s.type}} </td>
        </ng-container>
        <ng-container matColumnDef="status">
          <th mat-header-cell *matHeaderCellDef> Status </th>
          <td mat-cell *matCellDef="let s"> {{s.status}} </td>
        </ng-container>
        <tr mat-header-row *matHeaderRowDef="displayedColumns"></tr>
        <tr mat-row *matRowDef="let row; columns: displayedColumns;"></tr>
      </table>
      <div style="margin-top:12px;">
        <a mat-raised-button color="primary" [routerLink]="['/admin/install']">Add/Install Server</a>
      </div>
    </div>
  `,
  styles: [`
    .admin-servers { max-width: 1000px; margin: 16px auto; }
    table { width: 100%; }
  `]
})
export class AdminServersComponent implements OnInit {
  private svc = inject(McpServerService);
  readonly servers = signal<McpServer[]>([]);
  readonly displayedColumns = ['name', 'type', 'status'];

  ngOnInit(): void {
    this.svc.getServers().subscribe(list => this.servers.set(list));
  }
}
