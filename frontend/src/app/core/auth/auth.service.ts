import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable, Subject } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface User {
  id: string;
  email: string;
  name: string;
  groups: string[];
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private readonly _destroying$ = new Subject<void>();

  // BehaviorSubjects provide the latest value immediately to new subscribers
  isLoggedIn$ = new BehaviorSubject<boolean>(false);
  user$ = new BehaviorSubject<User | null>(null);

  constructor() {
    // Hydrate login state on service creation so shell/dashboard have data ASAP
    this.setLoginDisplay();
  }

  setLoginDisplay() {
    const basicToken = localStorage.getItem('basic_access_token');
    const isLoggedIn = !!basicToken;
    this.isLoggedIn$.next(isLoggedIn);
    // If we have a token, hydrate the current user from /auth/me
    if (isLoggedIn) {
      this.fetchMe()
        .then(me => {
          const user: User = {
            id: me?.subject || me?.email || 'current-user',
            email: me?.email || '',
            name: me?.name || me?.email || 'User',
            groups: Array.isArray(me?.groups) ? me.groups : []
          };
          this.user$.next(user);
        })
        .catch(() => {
          // Do not clear the user on transient failures; keep last known state
          // Optionally, emit a minimal user if needed.
        });
    } else {
      // No token present; ensure downstream consumers know we're logged out
      this.user$.next(null);
    }
  }

  async login(): Promise<void> {
    // Placeholder for future SSO login. For now, prefer Basic Auth tab.
    return Promise.resolve();
  }

  async loginWithBasicAuth(email: string, password: string): Promise<boolean> {
    // This is a simplified basic auth implementation
    // In a real application, you would send these credentials to your backend
    try {
      const response = await fetch(environment.apiUrl + '/auth/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      });

      if (response.ok) {
        const loginData = await response.json();
        const token = loginData?.access_token || loginData?.token;
        if (token) {
          localStorage.setItem('basic_access_token', token);
        }
        // Immediately fetch profile so we have groups/roles for guards and UI
        try {
          const me = await this.fetchMe();
          const user: User = {
            id: me?.subject || me?.email || email,
            email: me?.email || email,
            name: me?.name || email,
            groups: Array.isArray(me?.groups) ? me.groups : []
          };
          this.user$.next(user);
        } catch {
          // Fallback minimal user when /auth/me fails for any reason
          this.user$.next({ id: email, email, name: email, groups: [] });
        }
        this.isLoggedIn$.next(true);
        return true;
      }
      return false;
    } catch (error) {
      console.error('Basic auth login failed:', error);
      return false;
    }
  }

  logout(): void {
    localStorage.removeItem('basic_access_token');
    this.isLoggedIn$.next(false);
    this.user$.next(null);
  }

  private async getUserProfile(): Promise<void> { /* no-op for basic auth mode */ }

  hasGroup(groupName: string): Observable<boolean> {
    return new Observable<boolean>(observer => {
      this.user$.subscribe(user => {
        observer.next(user?.groups.includes(groupName) || false);
      });
    });
  }

  ngOnDestroy(): void {
    this._destroying$.next(undefined);
    this._destroying$.complete();
  }

  /**
   * Return the current basic access token (synchronous). May be null if not logged in.
   * This helper avoids direct localStorage access from components and centralises the token key.
   */
  getToken(): string | null {
    return localStorage.getItem('basic_access_token');
  }

  private async fetchMe(): Promise<any> {
    const token = localStorage.getItem('basic_access_token');
    if (!token) throw new Error('Missing token');
    const res = await fetch(environment.apiUrl + '/auth/me', {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    if (!res.ok) throw new Error('Cannot fetch /auth/me');
    return res.json();
  }
}