import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { BehaviorSubject, Observable, of } from 'rxjs';
import { tap, catchError, map } from 'rxjs/operators';
import { environment } from '../../../environments/environment';

interface AuthStatus { setup_required: boolean; timestamp: string }
interface LoginResponse { token: string; user: { username: string; role: string }; expires_in: number }
interface MeResponse { username: string; role: string; expires_at: number }

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly baseUrl = environment.apiUrl;
  private tokenKey = 'mcphub_token';
  private _authed$ = new BehaviorSubject<boolean>(!!this.getToken());

  authed$ = this._authed$.asObservable();

  constructor(private http: HttpClient) {}

  getToken(): string | null {
    return localStorage.getItem(this.tokenKey);
  }

  private setToken(token: string) {
    localStorage.setItem(this.tokenKey, token);
    this._authed$.next(true);
  }

  logout() {
    localStorage.removeItem(this.tokenKey);
    this._authed$.next(false);
  }

  isAuthenticated(): boolean {
    return !!this.getToken();
  }

  status(): Observable<AuthStatus> {
    return this.http.get<AuthStatus>(`${this.baseUrl}/auth/status`);
  }

  setup(username: string, password: string): Observable<any> {
    return this.http.post<any>(`${this.baseUrl}/auth/setup`, { username, password });
  }

  login(username: string, password: string): Observable<LoginResponse> {
    return this.http.post<LoginResponse>(`${this.baseUrl}/auth/login`, { username, password }).pipe(
      tap(res => this.setToken(res.token))
    );
  }

  me(): Observable<MeResponse> {
    return this.http.get<MeResponse>(`${this.baseUrl}/auth/me`).pipe(
      catchError(() => of({ username: '', role: 'guest', expires_at: 0 }))
    );
  }
}
