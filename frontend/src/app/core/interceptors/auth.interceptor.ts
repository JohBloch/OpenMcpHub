import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { MsalService } from '@azure/msal-angular';
import { switchMap, catchError, of } from 'rxjs';
import { environment } from '../../../environments/environment';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const msalService = inject(MsalService);

  // Only add token for API requests
  if (!req.url.startsWith(environment.apiUrl)) {
    return next(req);
  }

  const accounts = msalService.instance.getAllAccounts();
  
  if (accounts.length === 0) {
    return next(req);
  }

  const silentRequest = {
    scopes: environment.apiAuthScopes,
    account: accounts[0],
  };

  return msalService.acquireTokenSilent(silentRequest).pipe(
    switchMap(response => {
      const authReq = req.clone({
        setHeaders: {
          Authorization: `Bearer ${response.accessToken}`
        }
      });
      return next(authReq);
    }),
    catchError(() => {
      // If token acquisition fails, proceed without token
      return next(req);
    })
  );
};