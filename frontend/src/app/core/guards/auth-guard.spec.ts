import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { provideHttpClient } from '@angular/common/http';
import { authGuard } from './auth-guard';
import { AuthService } from '../services/auth';

const utilisateur = { id_utilisateur: 1, nom: 'A', prenom: 'B', email: 'a@b.sn', role: 'client', actif: true } as const;

describe('authGuard', () => {
  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({ providers: [provideRouter([]), provideHttpClient()] });
  });

  it('redirige vers /connexion sans session', () => {
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    expect(TestBed.runInInjectionContext(() => authGuard({} as never, {} as never))).toBe(false);
    expect(navigate).toHaveBeenCalledWith(['/connexion']);
  });

  it('laisse passer un utilisateur connecté', () => {
    localStorage.setItem('lc_user', JSON.stringify(utilisateur));
    expect(TestBed.inject(AuthService).estConnecte()).toBe(true);
    expect(TestBed.runInInjectionContext(() => authGuard({} as never, {} as never))).toBe(true);
  });
});
