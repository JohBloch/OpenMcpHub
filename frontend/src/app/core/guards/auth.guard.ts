import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { Observable, of, catchError, map } from 'rxjs';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../../environments/environment';

export const authGuard: CanActivateFn = (route, state): Observable<boolean> => {
  const router = inject(Router);
  const http = inject(HttpClient);

  const meUrl = `${environment.apiUrl.replace(/\/$/, '')}/auth/me`;
  return http.get(meUrl).pipe(
    map(() => true),
    catchError(() => { router.navigate(['/auth/login']); return of(false); })
  );
};

export const groupGuard = (requiredGroup: string): CanActivateFn => {
  return (route, state) => {
    const router = inject(Router);
    const http = inject(HttpClient);

    const meUrl = `${environment.apiUrl.replace(/\/$/, '')}/auth/me`;
    return http.get<{ groups: string[] }>(meUrl).pipe(
      map(me => {
        const hasRequiredGroup = me?.groups?.includes(requiredGroup);
        if (!hasRequiredGroup) {
          router.navigate(['/unauthorized']);
          return false;
        }
        return true;
      }),
      catchError(() => { router.navigate(['/unauthorized']); return of(false); })
    );
  };
};