import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { AuthService } from '../services/auth';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const jeton = auth.obtenirJeton();

  // Ajouter le Bearer token sauf pour login/inscription
  if (jeton && !req.url.includes('/auth/login') && !req.url.includes('/auth/inscription')) {
    req = req.clone({
      setHeaders: { Authorization: `Bearer ${jeton}` },
    });
  }
  return next(req);
};
