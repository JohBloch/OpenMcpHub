import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatExpansionModule } from '@angular/material/expansion';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTableModule } from '@angular/material/table';
import { MatCardModule } from '@angular/material/card';

@Component({
  selector: 'app-kafka-topics-panel',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatExpansionModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatIconModule,
    MatTableModule,
    MatCardModule
  ],
  template: `
  <div class="topics-panel">
    <div class="header">
      <h3>Topic Management</h3>
      <button mat-raised-button color="primary" (click)="refresh.emit()">
        <mat-icon>refresh</mat-icon>
        Refresh
      </button>
    </div>

    <mat-expansion-panel class="create-panel">
      <mat-expansion-panel-header>
        <mat-panel-title>Create Topic</mat-panel-title>
      </mat-expansion-panel-header>
      <form [formGroup]="form" class="create-form">
        <div class="row">
          <mat-form-field appearance="outline">
            <mat-label>Name</mat-label>
            <input matInput formControlName="name">
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>Partitions</mat-label>
            <input matInput type="number" formControlName="partitions" min="1">
          </mat-form-field>
          <mat-form-field appearance="outline">
            <mat-label>Replication Factor</mat-label>
            <input matInput type="number" formControlName="replication_factor" min="1">
          </mat-form-field>
        </div>
        <button mat-raised-button color="primary" (click)="submit()" [disabled]="form.invalid">
          <mat-icon>add</mat-icon>
          Create
        </button>
      </form>
    </mat-expansion-panel>

    <div *ngIf="topics?.length" class="topics-list">
      <h4>Existing Topics</h4>
      <table mat-table [dataSource]="topics" class="mat-elevation-z1">
        <ng-container matColumnDef="name">
          <th mat-header-cell *matHeaderCellDef>Name</th>
          <td mat-cell *matCellDef="let t">{{t}}</td>
        </ng-container>
        <ng-container matColumnDef="actions">
          <th mat-header-cell *matHeaderCellDef>Actions</th>
          <td mat-cell *matCellDef="let t">
            <button mat-icon-button color="warn" (click)="deleteTopic.emit(t)">
              <mat-icon>delete</mat-icon>
            </button>
          </td>
        </ng-container>
        <tr mat-header-row *matHeaderRowDef="displayedCols"></tr>
        <tr mat-row *matRowDef="let row; columns: displayedCols;"></tr>
      </table>
    </div>
  </div>
  `,
  styles: [`
    .topics-panel { padding:16px 0; }
    .header { display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; }
    .create-form { display:flex; flex-direction:column; gap:16px; }
    .row { display:flex; gap:16px; flex-wrap:wrap; }
    table { width:100%; margin-top:16px; }
  `]
})
export class KafkaTopicsPanelComponent {
  @Input() topics: string[] = [];
  @Output() refresh = new EventEmitter<void>();
  @Output() createTopic = new EventEmitter<{ name: string; partitions: number; replication_factor: number }>();
  @Output() deleteTopic = new EventEmitter<string>();

  displayedCols = ['name','actions'];

  private fb = new FormBuilder();
  form = this.fb.group({
    name: ['', Validators.required],
    partitions: [3, [Validators.required, Validators.min(1)]],
    replication_factor: [1, [Validators.required, Validators.min(1)]]
  });

  submit(){
    if (this.form.invalid) return;
    this.createTopic.emit(this.form.value as any);
    this.form.reset({ partitions:3, replication_factor:1 });
  }
}
