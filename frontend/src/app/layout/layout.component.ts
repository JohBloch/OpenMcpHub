import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { CommonModule } from '@angular/common';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { AuthService } from '../core/auth/auth.service';

@Component({
  selector: 'app-layout',
  standalone: true,
  imports: [CommonModule, RouterOutlet, MatButtonModule, MatIconModule],
  template: `
    <div class="app-layout">
      <header class="app-header">
        <div class="spacer"></div>
        <button mat-button color="primary" (click)="login()">
          <mat-icon>login</mat-icon>
          Login with Microsoft
        </button>
      </header>
      <router-outlet></router-outlet>
    </div>
  `,
  styles: [`
    .app-layout {
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }
    .app-header { display: flex; align-items: center; padding: 8px 12px; border-bottom: 1px solid #eee; }
    .spacer { flex: 1; }
  `]
})
export class LayoutComponent {
  private auth = inject(AuthService);
  login() { this.auth.login(); }
}