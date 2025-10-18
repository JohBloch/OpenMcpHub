import { HttpInterceptorFn } from '@angular/common/http';
import { environment } from '../../../environments/environment';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  // Only add token for API requests
  if (!req.url.startsWith(environment.apiUrl)) {
    return next(req);
  }
  // Try to use a locally stored token set by the Basic Auth flow
  const basicToken = localStorage.getItem('basic_access_token');
  if (basicToken) {
    const authReq = req.clone({ setHeaders: { Authorization: `Bearer ${basicToken}` } });
    return next(authReq);
  }
  return next(req);
};