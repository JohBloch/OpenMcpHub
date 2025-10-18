import { Component, Inject } from '@angular/core';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { CommonModule } from '@angular/common';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatChipsModule } from '@angular/material/chips';

@Component({
  selector: 'app-official-server-details-dialog',
  standalone: true,
  imports: [CommonModule, MatDialogModule, MatButtonModule, MatIconModule, MatChipsModule],
  template: `
    <h2 mat-dialog-title>
      <mat-icon>info</mat-icon>
      {{data.server.name}}
    </h2>
    <div mat-dialog-content>
      <p>{{data.server.description}}</p>
      <div class="row"><strong>Key:</strong>&nbsp;<code>{{data.key}}</code></div>
      <div class="row"><strong>Category:</strong>&nbsp;{{data.server.category}}</div>
      <div class="row"><strong>Status:</strong>&nbsp;{{data.server.status}}</div>
      <div class="row"><strong>Install:</strong>&nbsp;{{data.server.installation?.method}}
        <ng-container *ngIf="data.server.installation?.package"> · package: <code>{{data.server.installation?.package}}</code></ng-container>
        <ng-container *ngIf="data.server.installation?.instructions_url"> · guide: <a [href]="data.server.installation?.instructions_url" target="_blank" rel="noopener">open</a></ng-container>
      </div>
      <div class="row" *ngIf="(data.server.capabilities || []).length">
        <strong>Capabilities:</strong>
        <div class="chips">
          <mat-chip *ngFor="let c of data.server.capabilities">{{c}}</mat-chip>
        </div>
      </div>
      <div class="row" *ngIf="(data.server.configuration?.required_env || []).length">
        <strong>Required env:</strong>
        <div class="chips">
          <mat-chip *ngFor="let e of data.server.configuration.required_env">{{e}}</mat-chip>
        </div>
      </div>
      <div class="row" *ngIf="(data.server.configuration?.required_args || []).length">
        <strong>Required args:</strong>
        <div class="chips">
          <mat-chip *ngFor="let a of data.server.configuration.required_args">{{a}}</mat-chip>
        </div>
      </div>
      <div class="row" *ngIf="data.server.repository">
        <strong>Repository:</strong>&nbsp;<a [href]="data.server.repository" target="_blank" rel="noopener">{{data.server.repository}}</a>
      </div>
    </div>
    <div mat-dialog-actions align="end">
      <button mat-button mat-dialog-close>Close</button>
    </div>
  `,
  styles: [`
    h2 { display: flex; align-items: center; gap: 8px; }
    .row { margin: 8px 0; display: flex; align-items: baseline; flex-wrap: wrap; gap: 4px; }
    code { background: #f5f5f5; padding: 1px 4px; border-radius: 3px; }
    .chips { display: flex; gap: 4px; flex-wrap: wrap; }
  `]
})
export class OfficialServerDetailsDialog {
  constructor(
    @Inject(MAT_DIALOG_DATA) public data: { key: string; server: any },
    public dialogRef: MatDialogRef<OfficialServerDetailsDialog>
  ) {}
}
