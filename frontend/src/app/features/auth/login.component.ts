import { Component, inject } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatTabsModule } from '@angular/material/tabs';
import { MatIconModule } from '@angular/material/icon';
import { CommonModule } from '@angular/common';
import { AuthService } from '../../core/auth/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatCardModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatTabsModule,
    MatIconModule
  ],
  template: `
    <div class="login-container">
      <mat-card class="login-card">
        <mat-card-header>
          <mat-card-title>Login</mat-card-title>
          <mat-card-subtitle>Choose your authentication method</mat-card-subtitle>
        </mat-card-header>
        
        <mat-card-content>
          <mat-tab-group>
            <!-- Azure AD Login Tab -->
            <mat-tab label="Azure AD (coming soon)">
              <div class="tab-content">
                <p>Sign in with your organizational account</p>
                <button 
                  mat-raised-button 
                  color="primary" 
                  (click)="loginWithAzureAD()"
                  class="full-width">
                  <mat-icon>business</mat-icon>
                  Sign in with Azure AD
                </button>
              </div>
            </mat-tab>
            
            <!-- Basic Authentication Tab -->
            <mat-tab label="Basic Auth">
              <div class="tab-content">
                <form [formGroup]="loginForm" (ngSubmit)="onSubmit()">
                  <mat-form-field class="full-width">
                    <mat-label>Email</mat-label>
                    <input matInput type="email" formControlName="email" required>
                    <mat-error *ngIf="loginForm.get('email')?.hasError('required')">
                      Email is required
                    </mat-error>
                    <mat-error *ngIf="loginForm.get('email')?.hasError('email')">
                      Please enter a valid email
                    </mat-error>
                  </mat-form-field>
                  
                  <mat-form-field class="full-width">
                    <mat-label>Password</mat-label>
                    <input matInput 
                           [type]="hidePassword ? 'password' : 'text'" 
                           formControlName="password" 
                           required>
                    <button mat-icon-button matSuffix (click)="hidePassword = !hidePassword" type="button">
                      <mat-icon>{{hidePassword ? 'visibility_off' : 'visibility'}}</mat-icon>
                    </button>
                    <mat-error *ngIf="loginForm.get('password')?.hasError('required')">
                      Password is required
                    </mat-error>
                  </mat-form-field>
                  
                  <button 
                    mat-raised-button 
                    color="primary" 
                    type="submit" 
                    [disabled]="loginForm.invalid"
                    class="full-width">
                    <mat-icon>login</mat-icon>
                    Sign In
                  </button>
                </form>
                
                <div *ngIf="loginError" class="error-message">
                  {{loginError}}
                </div>
              </div>
            </mat-tab>
          </mat-tab-group>
        </mat-card-content>
      </mat-card>
    </div>
  `,
  styles: [`
    .login-container {
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
      background-color: #f5f5f5;
      padding: 20px;
    }
    
    .login-card {
      max-width: 400px;
      width: 100%;
    }
    
    .tab-content {
      padding: 24px 0;
    }
    
    .full-width {
      width: 100%;
      margin: 8px 0;
    }
    
    .error-message {
      color: #f44336;
      margin-top: 16px;
      text-align: center;
    }
    
    mat-form-field {
      margin-bottom: 16px;
    }
  `]
})
export class LoginComponent {
  private fb = inject(FormBuilder);
  private authService = inject(AuthService);
  private router = inject(Router);

  loginForm: FormGroup;
  hidePassword = true;
  loginError = '';

  constructor() {
    this.loginForm = this.fb.group({
      email: ['', [Validators.required, Validators.email]],
      password: ['', Validators.required]
    });
  }

  async loginWithAzureAD(): Promise<void> {
    try {
      await this.authService.login();
      this.router.navigate(['/dashboard']);
    } catch (error) {
      this.loginError = 'Azure AD login failed. Please try again.';
      console.error('Azure AD login error:', error);
    }
  }

  async onSubmit(): Promise<void> {
    if (this.loginForm.valid) {
      const { email, password } = this.loginForm.value;
      try {
        const success = await this.authService.loginWithBasicAuth(email, password);
        if (success) {
          this.router.navigate(['/dashboard']);
        } else {
          this.loginError = 'Invalid email or password. Please try again.';
        }
      } catch (error) {
        this.loginError = 'Login failed. Please try again.';
        console.error('Basic auth login error:', error);
      }
    }
  }
}