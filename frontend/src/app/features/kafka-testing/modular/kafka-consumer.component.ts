import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule, DatePipe } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatExpansionModule } from '@angular/material/expansion';
import { MatDividerModule } from '@angular/material/divider';

@Component({
  selector: 'app-kafka-consumer',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatIconModule,
    MatSelectModule,
    MatExpansionModule,
    MatDividerModule,
    DatePipe
  ],
  template: `
  <div class="consumer">
    <h3>Consume Messages</h3>
    <form [formGroup]="form" class="consumer-form">
      <div class="row">
        <mat-form-field appearance="outline">
          <mat-label>Topic</mat-label>
          <mat-select formControlName="topic">
            <mat-option *ngFor="let t of topics" [value]="t">{{t}}</mat-option>
          </mat-select>
        </mat-form-field>
        <mat-form-field appearance="outline">
          <mat-label>Max Messages</mat-label>
            <input matInput type="number" formControlName="maxMessages" min="1" max="100">
        </mat-form-field>
        <button mat-raised-button color="primary" (click)="submit()" [disabled]="form.invalid">
          <mat-icon>download</mat-icon>
          Consume
        </button>
      </div>
    </form>
    <div *ngIf="messages?.length" class="messages">
      <h4>Consumed Messages</h4>
      <mat-accordion>
        <mat-expansion-panel *ngFor="let m of messages; let i = index" class="message-panel">
          <mat-expansion-panel-header>
            <mat-panel-title>Message {{i+1}}</mat-panel-title>
            <mat-panel-description>Key: {{m.key || 'null'}} | Offset: {{m.offset}}</mat-panel-description>
          </mat-expansion-panel-header>
          <div class="message-body">
            <p><strong>Partition:</strong> {{m.partition}}</p>
            <p><strong>Offset:</strong> {{m.offset}}</p>
            <p><strong>Timestamp:</strong> {{m.timestamp | date:'medium'}}</p>
            <mat-divider></mat-divider>
            <pre>{{m.value}}</pre>
          </div>
        </mat-expansion-panel>
      </mat-accordion>
    </div>
  </div>
  `,
  styles: [`
    .consumer-form .row { display:flex; gap:16px; align-items:flex-end; flex-wrap:wrap; }
    .messages { margin-top:24px; }
    pre { background:#111; color:#e0e0e0; padding:8px; border-radius:4px; max-height:200px; overflow:auto; }
  `]
})
export class KafkaConsumerComponent {
  @Input() topics: string[] = [];
  @Input() messages: any[] = [];
  @Output() consume = new EventEmitter<{ topic: string; maxMessages: number }>();
  private fb = new FormBuilder();
  form = this.fb.group({
    topic: ['', Validators.required],
    maxMessages: [10, [Validators.required, Validators.min(1), Validators.max(100)]]
  });
  submit(){ if (this.form.valid) this.consume.emit(this.form.value as any); }
}
