import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { MsalService } from '@azure/msal-angular';
import { from, map, Observable, switchMap, of, catchError } from 'rxjs';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../../environments/environment';

export const authGuard: CanActivateFn = (route, state): Observable<boolean> => {
  const msalService = inject(MsalService);
  const router = inject(Router);

  return from(msalService.instance.initialize()).pipe(
    map(() => {
      const accounts = msalService.instance.getAllAccounts();
      const isAuthenticated = accounts.length > 0;

      if (!isAuthenticated) {
        router.navigate(['/auth/login']);
        return false;
      }

      return true;
    })
  );
};

export const groupGuard = (requiredGroup: string): CanActivateFn => {
  return (route, state) => {
    const msalService = inject(MsalService);
    const router = inject(Router);
    const http = inject(HttpClient);

    return from(msalService.instance.initialize()).pipe(
      switchMap(() => {
        const accounts = msalService.instance.getAllAccounts();
        if (accounts.length === 0) {
          router.navigate(['/auth/login']);
          return of(false);
        }
        const meUrl = `${environment.apiUrl.replace(/\/$/, '')}/auth/me`;
        return http.get<{ groups: string[] }>(meUrl).pipe(
          map(me => {
            // Replace with actual group check using 'requiredGroup'
            const hasRequiredGroup = me?.groups?.includes(requiredGroup);
            if (!hasRequiredGroup) {
              router.navigate(['/unauthorized']);
              return false;
            }
            return true;
          }),
          catchError(() => {
            router.navigate(['/unauthorized']);
            return of(false);
          })
        );
      })
    );
  };
};