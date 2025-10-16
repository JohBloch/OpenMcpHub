import { Component, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
  <section class="auth">
    <h2>Log ind</h2>
    <button *ngIf="auth.isAuthenticated()" type="button" (click)="doLogout()" class="logout">Log ud</button>
    <div class="notice" *ngIf="setupRequired()">
      Første gang? Opret en admin-bruger herunder.
    </div>
    <form (ngSubmit)="onSubmit()" #f="ngForm">
      <label>
        Brugernavn
        <input type="text" name="username" [(ngModel)]="username" required />
      </label>
      <label>
        Adgangskode
        <input type="password" name="password" [(ngModel)]="password" required />
      </label>
      <div class="actions">
        <button type="submit">{{ setupRequired() ? 'Opret og log ind' : 'Log ind' }}</button>
      </div>
      <div class="error" *ngIf="error()">{{ error() }}</div>
    </form>
  </section>
  `,
  styles: [`
    .auth { max-width: 420px; margin: 2rem auto; padding: 1rem; border: 1px solid #eee; border-radius: 8px; }
    label { display: block; margin-bottom: .75rem; }
    input { width: 100%; padding: .5rem .6rem; }
    .actions { margin-top: .5rem; }
    .error { margin-top: .5rem; color: #b00020; }
    .notice { margin-bottom: .75rem; padding: .5rem; background: #fff8e1; border: 1px solid #ffe082; border-radius: 4px; }
    .logout { float: right; background: #f5f5f5; border: 1px solid #ddd; padding: .3rem .6rem; font-size: .75rem; }
  `]
})
export class LoginComponent {
  username = '';
  password = '';
  error = signal('');
  setupRequired = signal(false);

  constructor(private auth: AuthService, private router: Router) {}

  ngOnInit(): void {
    this.auth.status().subscribe({
      next: s => this.setupRequired.set(!!s.setup_required),
      error: () => this.setupRequired.set(false)
    });
  }

  onSubmit(): void {
    const u = this.username.trim();
    const p = this.password.trim();
    if (!u || !p) { this.error.set('Udfyld brugernavn og adgangskode'); return; }
    const flow = this.setupRequired() ? this.auth.setup(u, p).pipe() : undefined;

    const afterSetup = () => this.auth.login(u, p).subscribe({
      next: () => this.router.navigate(['/mcp-servers']),
      error: (e) => this.error.set(e?.error?.detail || e?.message || 'Kunne ikke logge ind')
    });

    if (flow) {
      flow.subscribe({
        next: () => afterSetup(),
        error: (e) => this.error.set(e?.error?.detail || e?.message || 'Opsætning fejlede')
      });
    } else {
      afterSetup();
    }
  }

  doLogout(): void {
    this.auth.logout();
    this.username = '';
    this.password = '';
    this.error.set('Du er nu logget ud');
    this.setupRequired.set(false);
  }
}
