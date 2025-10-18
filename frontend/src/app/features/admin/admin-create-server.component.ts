import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { McpServerService } from '../../core/services/mcp-server.service';

@Component({
  standalone: true,
  selector: 'app-admin-create-server',
  imports: [CommonModule, ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatSelectModule, MatButtonModule, MatCardModule],
  template: `
  <mat-card>
    <h2>Create MCP Server</h2>
    <form [formGroup]="form" (ngSubmit)="submit()" class="form-grid">
      <mat-form-field appearance="outline">
        <mat-label>Name</mat-label>
        <input matInput formControlName="name" required />
      </mat-form-field>

      <mat-form-field appearance="outline">
        <mat-label>Type</mat-label>
        <mat-select formControlName="server_type" required>
          <mat-option value="file">file</mat-option>
          <mat-option value="api">api</mat-option>
          <mat-option value="kafka">kafka</mat-option>
          <mat-option value="database">database</mat-option>
          <mat-option value="confluence">confluence</mat-option>
          <mat-option value="custom">custom</mat-option>
        </mat-select>
      </mat-form-field>

      <mat-form-field appearance="outline">
        <mat-label>Endpoint URL (API only)</mat-label>
        <input matInput formControlName="endpoint_url" placeholder="https://example.org" />
      </mat-form-field>

      <mat-form-field appearance="outline" class="full">
        <mat-label>Configuration (JSON)</mat-label>
        <textarea matInput rows="8" formControlName="configurationText" placeholder='{"base_path":"/app/data/files"}'></textarea>
      </mat-form-field>

      <div class="actions">
        <button mat-raised-button color="primary" type="submit" [disabled]="form.invalid || submitting">Create</button>
      </div>
    </form>

    <section class="help" ngNonBindable>
      <h3>Quick examples</h3>
      <pre>
File:
&#123;
  "server_type":"file",
  "configuration":&#123;"base_path":"/app/data/files"&#125;
&#125;

Time (custom/uvx):
&#123;
  "server_type":"custom",
  "configuration":&#123;
    "command":"uvx",
    "args":["mcp-server-time","--local-timezone=America/New_York"],
    "skip_health_check":true
  &#125;
&#125;

Postgres (custom/npx):
&#123;
  "server_type":"custom",
  "configuration":&#123;
    "command":"npx",
    "args":["-y","@modelcontextprotocol/server-postgres","postgresql://localhost/mydb"],
    "skip_health_check":true
  &#125;
&#125;

Hevy (custom/npx + env):
&#123;
  "server_type":"custom",
  "configuration":&#123;
    "command":"npx",
    "args":["-y","hevy-mcp"],
    "env":&#123;"HEVY_API_KEY":"&lt;key&gt;"&#125;,
    "skip_health_check":true
  &#125;
&#125;
      </pre>
    </section>
  </mat-card>
  `,
  styles: [`
    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    .full { grid-column: 1 / -1; }
    .actions { grid-column: 1 / -1; }
    pre { background:#f7f7f7; padding:12px; border-radius:8px; overflow:auto; }
  `]
})
export class AdminCreateServerComponent {
  private fb = inject(FormBuilder);
  private api = inject(McpServerService);

  form: FormGroup = this.fb.group({
    name: ['', Validators.required],
    server_type: ['file', Validators.required],
    endpoint_url: [''],
    configurationText: ['{"base_path":"/app/data/files"}']
  });

  submitting = false;

  submit() {
    if (this.form.invalid || this.submitting) return;
    this.submitting = true;
    let config: any = {};
    const text = this.form.value['configurationText'] || '';
    try { config = text ? JSON.parse(text) : {}; } catch { config = {}; }

    const payload: any = {
      name: this.form.value['name'],
      server_type: this.form.value['server_type'],
      configuration: config
    };

    if (payload.server_type === 'api' && this.form.value['endpoint_url']) {
      payload.endpoint_url = this.form.value['endpoint_url'];
    }

    this.api.createServer(payload).subscribe({
      next: () => { this.submitting = false; alert('Server created'); },
      error: (err) => { this.submitting = false; alert('Create failed: ' + (err?.error?.detail || err.message)); }
    });
  }
}
