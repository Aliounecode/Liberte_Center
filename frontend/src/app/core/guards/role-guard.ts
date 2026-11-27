import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth';
import { Role } from '../models/utilisateur';

// Usage dans les routes : canActivate: [roleGuard(['admin', 'gestionnaire'])]
export const roleGuard = (rolesAutorises: Role[]): CanActivateFn => {
  return () => {
    const auth = inject(AuthService);
    const router = inject(Router);

    const role = auth.role();
    if (role && rolesAutorises.includes(role)) {
      return true;
    }
    router.navigate(['/']);
    return false;
  };
};
