import { Injectable, inject } from '@angular/core';
import { MsalService, MsalBroadcastService, MSAL_GUARD_CONFIG, MsalGuardConfiguration } from '@azure/msal-angular';
import { InteractionStatus, PopupRequest, RedirectRequest, AuthenticationResult, SilentRequest, InteractionType } from '@azure/msal-browser';
import { Observable, Subject, filter, takeUntil } from 'rxjs';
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
  private authService = inject(MsalService);
  private msalBroadcastService = inject(MsalBroadcastService);
  private msalGuardConfig = inject(MSAL_GUARD_CONFIG);

  isLoggedIn$ = new Subject<boolean>();
  user$ = new Subject<User | null>();

  constructor() {
    this.msalBroadcastService.inProgress$
      .pipe(
        filter((status: InteractionStatus) => status === InteractionStatus.None),
        takeUntil(this._destroying$)
      )
      .subscribe(() => {
        this.setLoginDisplay();
      });
  }

  setLoginDisplay() {
    const accounts = this.authService.instance.getAllAccounts();
    const isLoggedIn = accounts.length > 0;
    this.isLoggedIn$.next(isLoggedIn);
    
    if (isLoggedIn && accounts[0]) {
      this.getUserProfile();
    } else {
      this.user$.next(null);
    }
  }

  async login(): Promise<void> {
    // Use popup by default for better UX in SPA
    const loginRequest: PopupRequest = {
  scopes: environment.apiAuthScopes,
    };
    await this.authService.loginPopup(loginRequest);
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
        const userData = await response.json();
        this.user$.next(userData);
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
    this.authService.logoutPopup({
      mainWindowRedirectUri: '/',
    });
  }

  private async getUserProfile(): Promise<void> {
    const accounts = this.authService.instance.getAllAccounts();
    if (accounts.length === 0) return;

    const silentRequest: SilentRequest = {
      scopes: environment.graphScopes,
      account: accounts[0],
    };

    try {
      this.authService.acquireTokenSilent(silentRequest).subscribe(async (response) => {
        try {
          // Get user info from Microsoft Graph
          const userResponse = await fetch(environment.graphMeUri, {
            headers: {
              'Authorization': `Bearer ${response.accessToken}`,
            },
          });

          if (userResponse.ok) {
            const userData = await userResponse.json();
            
            // Get user groups
            const groupsResponse = await fetch('https://graph.microsoft.com/v1.0/me/memberOf', {
              headers: {
                'Authorization': `Bearer ${response.accessToken}`,
              },
            });

            let groups: string[] = [];
            if (groupsResponse.ok) {
              const groupsData = await groupsResponse.json();
              groups = groupsData.value.map((group: any) => group.displayName);
            }

            const user: User = {
              id: userData.id,
              email: userData.userPrincipalName || userData.mail,
              name: userData.displayName,
              groups: groups,
            };

            this.user$.next(user);
          }
        } catch (error) {
          console.error('Failed to fetch user data:', error);
        }
      });
    } catch (error) {
      console.error('Failed to get user profile:', error);
    }
  }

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
}