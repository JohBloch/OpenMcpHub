import { Component, Inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';

@Component({
  selector: 'app-db-install-dialog',
  standalone: true,
  imports: [CommonModule, MatDialogModule, ReactiveFormsModule, MatFormFieldModule, MatInputModule, MatButtonModule],
  template: `
    <h2 mat-dialog-title>Install {{data.displayName}}</h2>
    <form [formGroup]="form" (ngSubmit)="submit()" mat-dialog-content class="form">
      <mat-form-field appearance="outline" class="full">
        <mat-label>Name</mat-label>
        <input matInput placeholder="my-{{data.key}}" formControlName="name" />
      </mat-form-field>
      <mat-form-field appearance="outline" class="full">
        <mat-label>Connection string</mat-label>
        <input matInput placeholder="{{data.example}}" formControlName="connection_string" />
      </mat-form-field>
    </form>
    <div mat-dialog-actions align="end">
      <button mat-button mat-dialog-close>Cancel</button>
      <button mat-raised-button color="primary" (click)="submit()" [disabled]="form.invalid">Install</button>
    </div>
  `,
  styles: [`
    .form { display: flex; flex-direction: column; gap: 12px; width: 100%; }
    .full { width: 100%; }
  `]
})
export class DbInstallDialog {
  constructor(
    private fb: FormBuilder,
    @Inject(MAT_DIALOG_DATA) public data: { key: string; displayName: string; example: string },
    private ref: MatDialogRef<DbInstallDialog>
  ) {
    this.form = this.fb.group({
      name: ['',[Validators.required]],
      connection_string: ['', [Validators.required]]
    });
    this.form.patchValue({ name: `my-${data.key}` });
  }

  form;
  submit() {
    if (this.form.valid) this.ref.close(this.form.value);
  }
}
