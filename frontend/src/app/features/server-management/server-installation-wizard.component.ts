import { Component, OnInit, inject, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { MatDialogModule, MatDialogRef, MAT_DIALOG_DATA } from '@angular/material/dialog';
import { MatStepperModule } from '@angular/material/stepper';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatCardModule } from '@angular/material/card';
import { MatChipsModule } from '@angular/material/chips';
import { MatSnackBarModule, MatSnackBar } from '@angular/material/snack-bar';

import { McpServerService } from '../../core/services/mcp-server.service';
import { McpServer, InstallationGuide, InstallationStep } from '../../core/models/mcp-server.types';

export interface ServerInstallationDialogData {
  server: McpServer;
}

@Component({
  selector: 'app-server-installation-wizard',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatStepperModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatIconModule,
    MatSelectModule,
    MatCheckboxModule,
    MatProgressBarModule,
    MatCardModule,
    MatChipsModule,
    MatSnackBarModule
  ],
  template: `
    <div class="installation-wizard">
      <div class="wizard-header">
        <h2 mat-dialog-title>
          <mat-icon>download</mat-icon>
          Install {{server.name}}
        </h2>
        <p class="server-description">{{server.description}}</p>
      </div>

      <mat-stepper [linear]="true" #stepper class="installation-stepper">
        
        <!-- Step 1: Prerequisites -->
        <mat-step [stepControl]="prerequisitesForm" label="Prerequisites">
          <form [formGroup]="prerequisitesForm">
            <div class="step-content">
              <h3>System Requirements</h3>
              
              <div class="requirements-list" *ngIf="installationGuide?.prerequisites">
                <div *ngFor="let req of installationGuide?.prerequisites; let i = index" class="requirement-item">
                  <mat-checkbox 
                    [formControlName]="'req_' + i"
                    [required]="req.required">
                    <div class="requirement-content">
                      <span class="requirement-title">{{req.name}}</span>
                      <p class="requirement-description">{{req.description}}</p>
                      <div class="requirement-details" *ngIf="req.version || req.installUrl">
                        <span *ngIf="req.version" class="version">Version: {{req.version}}</span>
                        <a *ngIf="req.installUrl" [href]="req.installUrl" target="_blank" class="install-link">
                          <mat-icon>open_in_new</mat-icon>
                          Install Guide
                        </a>
                      </div>
                    </div>
                  </mat-checkbox>
                </div>
              </div>

              <mat-form-field appearance="outline" class="full-width">
                <mat-label>Installation Directory</mat-label>
                <input matInput formControlName="installPath" 
                       placeholder="C:\MCP\Servers\{{server.name}}">
                <mat-hint>Choose where to install the MCP server</mat-hint>
              </mat-form-field>
            </div>

            <div class="step-actions">
              <button mat-raised-button color="primary" 
                      matStepperNext 
                      [disabled]="prerequisitesForm.invalid">
                Next
              </button>
            </div>
          </form>
        </mat-step>

        <!-- Step 2: Configuration -->
        <mat-step [stepControl]="configurationForm" label="Configuration">
          <form [formGroup]="configurationForm">
            <div class="step-content">
              <h3>Server Configuration</h3>

              <div class="config-section">
                <h4>Connection Settings</h4>
                <div class="form-row">
                  <mat-form-field appearance="outline">
                    <mat-label>Server Name</mat-label>
                    <input matInput formControlName="serverName" 
                           [value]="server.name">
                  </mat-form-field>

                  <mat-form-field appearance="outline">
                    <mat-label>Port</mat-label>
                    <input matInput type="number" formControlName="port" 
                           min="1024" max="65535">
                  </mat-form-field>
                </div>
              </div>

              <div class="config-section" *ngIf="installationGuide?.configurationOptions">
                <h4>Additional Options</h4>
                <div *ngFor="let option of installationGuide?.configurationOptions" class="config-option">
                  <mat-form-field appearance="outline" class="full-width">
                    <mat-label>{{option.name}}</mat-label>
                    <input matInput 
                           [formControlName]="'config_' + option.key"
                           [placeholder]="option.defaultValue"
                           [required]="option.required">
                    <mat-hint>{{option.description}}</mat-hint>
                  </mat-form-field>
                </div>
              </div>

              <div class="config-section">
                <h4>Environment Variables</h4>
                <mat-form-field appearance="outline" class="full-width">
                  <mat-label>Environment Variables (JSON)</mat-label>
                  <textarea matInput formControlName="environmentVariables" 
                            rows="4" 
                            placeholder='{"API_KEY": "your-key", "DEBUG": "true"}'>
                  </textarea>
                  <mat-hint>Optional environment variables in JSON format</mat-hint>
                </mat-form-field>
              </div>
            </div>

            <div class="step-actions">
              <button mat-button matStepperPrevious>Back</button>
              <button mat-raised-button color="primary" 
                      matStepperNext 
                      [disabled]="configurationForm.invalid">
                Next
              </button>
            </div>
          </form>
        </mat-step>

        <!-- Step 3: Installation -->
        <mat-step label="Installation">
          <div class="step-content">
            <h3>Installing {{server.name}}</h3>

            <div class="installation-progress" *ngIf="installing">
              <mat-progress-bar mode="indeterminate"></mat-progress-bar>
              <p class="progress-text">{{installationStatus}}</p>
            </div>

            <div class="installation-steps" *ngIf="installationGuide?.installation_steps">
              <div *ngFor="let step of installationGuide?.installation_steps; let i = index" 
                   class="installation-step"
                   [class.completed]="completedSteps.has(i)"
                   [class.current]="currentStep === i"
                   [class.failed]="failedSteps.has(i)">
                
                <div class="step-header">
                  <mat-icon *ngIf="completedSteps.has(i)" class="step-icon success">check_circle</mat-icon>
                  <mat-icon *ngIf="failedSteps.has(i)" class="step-icon error">error</mat-icon>
                  <mat-icon *ngIf="currentStep === i && !completedSteps.has(i) && !failedSteps.has(i)" 
                            class="step-icon current">play_circle</mat-icon>
                  <mat-icon *ngIf="currentStep < i && !completedSteps.has(i)" 
                            class="step-icon pending">radio_button_unchecked</mat-icon>
                  
                  <span class="step-title">{{step.name}}</span>
                </div>
                
                <p class="step-description">{{step.description}}</p>
                
                <div class="step-command" *ngIf="step.command">
                  <code>{{step.command}}</code>
                </div>
              </div>
            </div>

            <div class="installation-result" *ngIf="installationComplete">
              <mat-card [class]="installationSuccess ? 'success-card' : 'error-card'">
                <mat-card-content>
                  <div class="result-header">
                    <mat-icon [class]="installationSuccess ? 'success-icon' : 'error-icon'">
                      {{installationSuccess ? 'check_circle' : 'error'}}
                    </mat-icon>
                    <h4>{{installationSuccess ? 'Installation Successful!' : 'Installation Failed'}}</h4>
                  </div>
                  
                  <p>{{installationMessage}}</p>
                  
                  <div *ngIf="installationSuccess && serverConfig" class="server-config">
                    <h5>Server Configuration:</h5>
                    <pre>{{serverConfig | json}}</pre>
                  </div>
                </mat-card-content>
              </mat-card>
            </div>
          </div>

          <div class="step-actions">
            <button mat-button matStepperPrevious [disabled]="installing">Back</button>
            <button mat-raised-button color="primary" 
                    (click)="startInstallation()" 
                    [disabled]="installing || installationComplete">
              <mat-icon>download</mat-icon>
              Start Installation
            </button>
            <button mat-raised-button color="primary" 
                    *ngIf="installationSuccess"
                    (click)="testConnection()">
              <mat-icon>wifi</mat-icon>
              Test Connection
            </button>
          </div>
        </mat-step>

        <!-- Step 4: Completion -->
        <mat-step label="Complete" *ngIf="installationSuccess">
          <div class="step-content">
            <div class="completion-content">
              <mat-icon class="completion-icon">celebration</mat-icon>
              <h3>{{server.name}} is Ready!</h3>
              
              <p>Your MCP server has been successfully installed and configured.</p>
              
              <div class="server-info">
                <h4>Connection Details:</h4>
                <div class="info-row">
                  <span class="label">Server Name:</span>
                  <span class="value">{{configurationForm.get('serverName')?.value}}</span>
                </div>
                <div class="info-row">
                  <span class="label">Port:</span>
                  <span class="value">{{configurationForm.get('port')?.value}}</span>
                </div>
                <div class="info-row">
                  <span class="label">Installation Path:</span>
                  <span class="value">{{prerequisitesForm.get('installPath')?.value}}</span>
                </div>
              </div>

              <div class="next-steps">
                <h4>Next Steps:</h4>
                <ul>
                  <li>The server will be added to your MCP server list</li>
                  <li>You can start using it in your MCP client applications</li>
                  <li>Check the documentation for usage examples</li>
                </ul>
              </div>
            </div>
          </div>

          <div class="step-actions">
            <button mat-raised-button color="primary" (click)="completeInstallation()">
              <mat-icon>check</mat-icon>
              Finish
            </button>
          </div>
        </mat-step>

      </mat-stepper>
    </div>
  `,
  styles: [`
    .installation-wizard {
      width: 100%;
      max-width: 800px;
      margin: 0 auto;
    }

    .wizard-header {
      text-align: center;
      margin-bottom: 24px;
    }

    .wizard-header h2 {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      margin: 0 0 8px 0;
      color: #1976d2;
    }

    .server-description {
      color: #666;
      margin: 0;
    }

    .installation-stepper {
      margin-top: 24px;
    }

    .step-content {
      padding: 24px 0;
    }

    .step-actions {
      margin-top: 24px;
      display: flex;
      gap: 12px;
    }

    .requirements-list {
      margin: 16px 0;
    }

    .requirement-item {
      margin-bottom: 16px;
      border: 1px solid #e0e0e0;
      border-radius: 4px;
      padding: 16px;
    }

    .requirement-content {
      margin-left: 8px;
    }

    .requirement-title {
      font-weight: 500;
      display: block;
      margin-bottom: 4px;
    }

    .requirement-description {
      margin: 8px 0;
      color: #666;
      font-size: 14px;
    }

    .requirement-details {
      display: flex;
      gap: 16px;
      align-items: center;
      margin-top: 8px;
    }

    .version {
      font-size: 12px;
      color: #999;
    }

    .install-link {
      display: flex;
      align-items: center;
      gap: 4px;
      font-size: 12px;
      text-decoration: none;
      color: #1976d2;
    }

    .form-row {
      display: flex;
      gap: 16px;
      margin-bottom: 16px;
    }

    .form-row > * {
      flex: 1;
    }

    .full-width {
      width: 100%;
    }

    .config-section {
      margin-bottom: 24px;
    }

    .config-section h4 {
      margin: 0 0 16px 0;
      color: #333;
    }

    .config-option {
      margin-bottom: 16px;
    }

    .installation-progress {
      margin: 24px 0;
      text-align: center;
    }

    .progress-text {
      margin-top: 16px;
      color: #666;
    }

    .installation-steps {
      margin: 24px 0;
    }

    .installation-step {
      margin-bottom: 16px;
      padding: 16px;
      border: 1px solid #e0e0e0;
      border-radius: 4px;
      transition: all 0.3s ease;
    }

    .installation-step.completed {
      border-color: #4caf50;
      background-color: #f1f8e9;
    }

    .installation-step.current {
      border-color: #2196f3;
      background-color: #e3f2fd;
    }

    .installation-step.failed {
      border-color: #f44336;
      background-color: #ffebee;
    }

    .step-header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 8px;
    }

    .step-icon {
      width: 20px;
      height: 20px;
      font-size: 20px;
    }

    .step-icon.success {
      color: #4caf50;
    }

    .step-icon.error {
      color: #f44336;
    }

    .step-icon.current {
      color: #2196f3;
    }

    .step-icon.pending {
      color: #999;
    }

    .step-title {
      font-weight: 500;
    }

    .step-description {
      margin: 8px 0;
      color: #666;
      font-size: 14px;
    }

    .step-command {
      margin-top: 8px;
      padding: 8px 12px;
      background: #f5f5f5;
      border-radius: 4px;
      font-family: monospace;
    }

    .installation-result {
      margin: 24px 0;
    }

    .success-card {
      border-left: 4px solid #4caf50;
    }

    .error-card {
      border-left: 4px solid #f44336;
    }

    .result-header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 16px;
    }

    .success-icon {
      color: #4caf50;
    }

    .error-icon {
      color: #f44336;
    }

    .server-config {
      margin-top: 16px;
    }

    .server-config pre {
      background: #f5f5f5;
      padding: 12px;
      border-radius: 4px;
      font-size: 12px;
      overflow-x: auto;
    }

    .completion-content {
      text-align: center;
      padding: 24px;
    }

    .completion-icon {
      font-size: 64px;
      color: #4caf50;
      margin-bottom: 16px;
    }

    .server-info {
      margin: 24px 0;
      text-align: left;
      background: #f8f9fa;
      padding: 16px;
      border-radius: 4px;
    }

    .info-row {
      display: flex;
      justify-content: space-between;
      margin-bottom: 8px;
    }

    .label {
      font-weight: 500;
    }

    .value {
      color: #666;
    }

    .next-steps {
      margin-top: 24px;
      text-align: left;
    }

    .next-steps ul {
      margin: 16px 0;
      padding-left: 24px;
    }

    .next-steps li {
      margin-bottom: 8px;
      color: #666;
    }

    @media (max-width: 768px) {
      .form-row {
        flex-direction: column;
      }

      .requirement-details {
        flex-direction: column;
        align-items: flex-start;
        gap: 8px;
      }
    }
  `]
})
export class ServerInstallationWizardComponent implements OnInit {
  private fb = inject(FormBuilder);
  private mcpService = inject(McpServerService);
  private snackBar = inject(MatSnackBar);
  private dialogRef = inject(MatDialogRef<ServerInstallationWizardComponent>);
  private data = inject(MAT_DIALOG_DATA) as ServerInstallationDialogData;

  server: McpServer;
  installationGuide?: InstallationGuide;

  prerequisitesForm: FormGroup;
  configurationForm: FormGroup;

  installing = false;
  installationComplete = false;
  installationSuccess = false;
  installationStatus = '';
  installationMessage = '';
  serverConfig: any = null;

  currentStep = -1;
  completedSteps = new Set<number>();
  failedSteps = new Set<number>();

  constructor() {
    this.server = this.data.server;

    this.prerequisitesForm = this.fb.group({
      installPath: [`C:\\MCP\\Servers\\${this.server.name}`, Validators.required]
    });

    this.configurationForm = this.fb.group({
      serverName: [this.server.name, Validators.required],
      port: [8080, [Validators.required, Validators.min(1024), Validators.max(65535)]],
      environmentVariables: ['{}']
    });
  }

  ngOnInit(): void {
    this.loadInstallationGuide();
  }

  loadInstallationGuide(): void {
    this.mcpService.getServerInstallationGuide(this.server.id.toString()).subscribe({
      next: (guide) => {
        this.installationGuide = guide;
        this.setupPrerequisiteControls();
        this.setupConfigurationControls();
      },
      error: (error) => {
        console.error('Failed to load installation guide:', error);
        this.snackBar.open('Failed to load installation guide', 'Close', { duration: 3000 });
      }
    });
  }

  setupPrerequisiteControls(): void {
    if (!this.installationGuide?.prerequisites) return;

    const controls: any = { ...this.prerequisitesForm.controls };
    
    this.installationGuide.prerequisites.forEach((req, index) => {
      controls[`req_${index}`] = this.fb.control(false, req.required ? Validators.requiredTrue : []);
    });

    this.prerequisitesForm = this.fb.group(controls);
  }

  setupConfigurationControls(): void {
    if (!this.installationGuide?.configurationOptions) return;

    const controls: any = { ...this.configurationForm.controls };
    
    this.installationGuide.configurationOptions.forEach(option => {
      const validators = option.required ? [Validators.required] : [];
      controls[`config_${option.key}`] = this.fb.control(option.defaultValue || '', validators);
    });

    this.configurationForm = this.fb.group(controls);
  }

  startInstallation(): void {
    this.installing = true;
    this.installationComplete = false;
    this.currentStep = 0;
    this.completedSteps.clear();
    this.failedSteps.clear();

    this.executeInstallationSteps();
  }

  executeInstallationSteps(): void {
    if (!this.installationGuide?.installation_steps) {
      this.completeInstallationWithError('No installation steps found');
      return;
    }

    const steps = this.installationGuide.installation_steps;
    this.executeStep(0, steps);
  }

  executeStep(stepIndex: number, steps: InstallationStep[]): void {
    if (stepIndex >= steps.length) {
      this.completeInstallationWithSuccess();
      return;
    }

    this.currentStep = stepIndex;
    const step = steps[stepIndex];
    this.installationStatus = `${step.name}...`;

    // Simulate step execution
    setTimeout(() => {
      // Mock installation logic - in real implementation, this would call actual installation APIs
      const success = Math.random() > 0.1; // 90% success rate for demo

      if (success) {
        this.completedSteps.add(stepIndex);
        this.executeStep(stepIndex + 1, steps);
      } else {
        this.failedSteps.add(stepIndex);
        this.completeInstallationWithError(`Failed at step: ${step.name}`);
      }
    }, 1000 + Math.random() * 2000); // Random delay between 1-3 seconds
  }

  completeInstallationWithSuccess(): void {
    this.installing = false;
    this.installationComplete = true;
    this.installationSuccess = true;
    this.installationStatus = 'Installation completed successfully';
    this.installationMessage = `${this.server.name} has been installed and configured successfully.`;
    
    // Create server configuration
    this.serverConfig = {
      name: this.configurationForm.get('serverName')?.value,
      port: this.configurationForm.get('port')?.value,
      path: this.prerequisitesForm.get('installPath')?.value,
      environment: JSON.parse(this.configurationForm.get('environmentVariables')?.value || '{}')
    };

    this.snackBar.open('Installation completed successfully!', 'Close', { duration: 3000 });
  }

  completeInstallationWithError(message: string): void {
    this.installing = false;
    this.installationComplete = true;
    this.installationSuccess = false;
    this.installationStatus = 'Installation failed';
    this.installationMessage = message;

    this.snackBar.open('Installation failed. Please check the logs.', 'Close', { duration: 5000 });
  }

  testConnection(): void {
    if (!this.serverConfig) return;

    this.snackBar.open('Testing connection...', 'Close', { duration: 2000 });
    
    // Mock connection test
    setTimeout(() => {
      this.snackBar.open('Connection test successful!', 'Close', { duration: 3000 });
    }, 2000);
  }

  completeInstallation(): void {
    // Add server to user's server list
    if (this.serverConfig) {
      this.mcpService.addInstalledServer({
        ...this.server,
        name: this.serverConfig.name,
        installed: true,
        config: this.serverConfig
      } as McpServer).subscribe({
        next: () => {
          this.snackBar.open('Server added to your collection!', 'Close', { duration: 3000 });
          this.dialogRef.close({ success: true, server: this.serverConfig });
        },
        error: (error) => {
          console.error('Failed to add server:', error);
          this.snackBar.open('Failed to add server to collection', 'Close', { duration: 3000 });
        }
      });
    }
  }
}