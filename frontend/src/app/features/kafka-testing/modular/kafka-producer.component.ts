import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';

@Component({
  selector: 'app-kafka-producer',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatIconModule,
    MatSelectModule
  ],
  template: `
  <div class="producer">
    <h3>Send Message</h3>
    <form [formGroup]="form" class="producer-form">
      <mat-form-field appearance="outline" class="full-width">
        <mat-label>Topic</mat-label>
        <mat-select formControlName="topic">
          <mat-option *ngFor="let t of topics" [value]="t">{{t}}</mat-option>
        </mat-select>
      </mat-form-field>
      <mat-form-field appearance="outline" class="full-width">
        <mat-label>Key (optional)</mat-label>
        <input matInput formControlName="key">
      </mat-form-field>
      <mat-form-field appearance="outline" class="full-width">
        <mat-label>Value</mat-label>
        <textarea matInput rows="4" formControlName="value"></textarea>
      </mat-form-field>
      <button mat-raised-button color="primary" (click)="submit()" [disabled]="form.invalid">
        <mat-icon>send</mat-icon>
        Send
      </button>
    </form>
  </div>
  `,
  styles: [`
    .producer-form { display:flex; flex-direction:column; gap:16px; max-width:600px; }
    .full-width { width:100%; }
  `]
})
export class KafkaProducerComponent {
  @Input() topics: string[] = [];
  @Output() sendMessage = new EventEmitter<{ topic: string; key?: string; value: string }>();
  private fb = new FormBuilder();
  form = this.fb.group({
    topic: ['', Validators.required],
    key: [''],
    value: ['', Validators.required]
  });
  submit(){ if (this.form.valid) { this.sendMessage.emit(this.form.value as any); this.form.patchValue({ key:'', value:'' }); } }
}
