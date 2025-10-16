import { Component, EventEmitter, Output, Input, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { KafkaConfig } from '../../../core/models/mcp-server.types';

@Component({
  selector: 'app-kafka-connection-form',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatCardModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatIconModule,
    MatSelectModule,
    MatProgressSpinnerModule
  ],
  template: `
  <mat-card class="connection-card">
    <mat-card-header>
      <mat-card-title><mat-icon>settings_ethernet</mat-icon> Kafka Connection</mat-card-title>
    </mat-card-header>
    <mat-card-content>
      <form [formGroup]="form" class="connection-form">
        <mat-form-field appearance="outline" class="full-width">
          <mat-label>Bootstrap Servers</mat-label>
          <input matInput formControlName="bootstrap_servers" placeholder="localhost:9092">
          <mat-hint>Comma-separated list of brokers</mat-hint>
        </mat-form-field>
        <div class="row">
          <mat-form-field appearance="outline">
            <mat-label>Security Protocol</mat-label>
            <mat-select formControlName="security_protocol">
              <mat-option value="PLAINTEXT">PLAINTEXT</mat-option>
              <mat-option value="SSL">SSL</mat-option>
              <mat-option value="SASL_PLAINTEXT">SASL_PLAINTEXT</mat-option>
              <mat-option value="SASL_SSL">SASL_SSL</mat-option>
            </mat-select>
          </mat-form-field>
          <mat-form-field *ngIf="showSasl" appearance="outline">
            <mat-label>SASL Mechanism</mat-label>
            <mat-select formControlName="sasl_mechanism">
              <mat-option value="PLAIN">PLAIN</mat-option>
              <mat-option value="SCRAM-SHA-256">SCRAM-SHA-256</mat-option>
              <mat-option value="SCRAM-SHA-512">SCRAM-SHA-512</mat-option>
            </mat-select>
          </mat-form-field>
        </div>
        <div class="row" *ngIf="showSasl">
          <mat-form-field appearance="outline">
            <mat-label>Username</mat-label>
            <input matInput formControlName="username">
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>Password</mat-label>
            <input matInput type="password" formControlName="password">
          </mat-form-field>
        </div>
      </form>
    </mat-card-content>
    <mat-card-actions>
      <button mat-raised-button color="primary" (click)="emitConnect()" [disabled]="form.invalid || testing">
        <mat-spinner diameter="20" *ngIf="testing"></mat-spinner>
        <mat-icon *ngIf="!testing">wifi</mat-icon>
        Connect
      </button>
      <button mat-button (click)="health.emit()" [disabled]="!connectionTested || testing">
        <mat-icon>favorite</mat-icon>
        Health
      </button>
    </mat-card-actions>
  </mat-card>
  `,
  styles: [`
    .connection-card { margin-bottom:24px; }
    .full-width { width:100%; }
    .row { display:flex; gap:16px; }
    form.connection-form { display:flex; flex-direction:column; gap:16px; }
  `]
})
export class KafkaConnectionFormComponent {
  private fb = inject(FormBuilder);
  @Input() testing = false;
  @Input() connectionTested = false;
  @Output() connect = new EventEmitter<KafkaConfig>();
  @Output() health = new EventEmitter<void>();

  form = this.fb.group({
    bootstrap_servers: ['localhost:9092', Validators.required],
    security_protocol: ['PLAINTEXT', Validators.required],
    sasl_mechanism: [''],
    username: [''],
    password: ['']
  });

  constructor(){
  this.form.get('security_protocol')!.valueChanges.subscribe(p => this.updateSaslValidators(p || ''));
  }

  get showSasl() { return this.form.get('security_protocol')!.value?.includes('SASL'); }

  private updateSaslValidators(protocol: string){
    const needs = protocol?.includes('SASL');
    const fields = ['sasl_mechanism','username','password'];
    fields.forEach(f => {
      const ctrl = this.form.get(f)!;
      if (needs) ctrl.setValidators([Validators.required]); else ctrl.clearValidators();
      ctrl.updateValueAndValidity();
    });
  }

  emitConnect(){ if (this.form.valid) this.connect.emit(this.form.value as KafkaConfig); }
}
