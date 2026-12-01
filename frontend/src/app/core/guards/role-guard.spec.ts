import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { provideHttpClient } from '@angular/common/http';
import { roleGuard } from './role-guard';

function connecter(role: string): void {
  localStorage.setItem(
    'lc_user',
    JSON.stringify({ id_utilisateur: 1, nom: 'A', prenom: 'B', email: 'a@b.sn', role, actif: true }),
  );
}

describe('roleGuard', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  function executer(roles: Parameters<typeof roleGuard>[0]) {
    TestBed.configureTestingModule({ providers: [provideRouter([]), provideHttpClient()] });
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const resultat = TestBed.runInInjectionContext(() => roleGuard(roles)({} as never, {} as never));
    return { resultat, navigate };
  }

  it('autorise un rôle listé', () => {
    connecter('gestionnaire');
    expect(executer(['gestionnaire', 'admin']).resultat).toBe(true);
  });

  it('refuse un autre rôle et renvoie à l\'accueil', () => {
    connecter('client');
    const { resultat, navigate } = executer(['gestionnaire', 'admin']);
    expect(resultat).toBe(false);
    expect(navigate).toHaveBeenCalledWith(['/']);
  });

  it('refuse un visiteur non connecté', () => {
    expect(executer(['client']).resultat).toBe(false);
  });
});
