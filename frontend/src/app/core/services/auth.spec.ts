import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AuthService } from './auth';
import { API_URL } from './api.config';

describe('AuthService', () => {
  let ctrl: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    ctrl = TestBed.inject(HttpTestingController);
  });
  afterEach(() => ctrl.verify());

  it('enregistre la session après connexion puis la supprime à la déconnexion', () => {
    const auth = TestBed.inject(AuthService);
    expect(auth.estConnecte()).toBe(false);

    auth.login('a@b.sn', 'secret').subscribe();
    const req = ctrl.expectOne(`${API_URL}/auth/login`);
    expect(req.request.method).toBe('POST');
    req.flush({
      access_token: 'jeton', token_type: 'bearer',
      utilisateur: { id_utilisateur: 1, nom: 'A', prenom: 'B', email: 'a@b.sn', role: 'gestionnaire', actif: true },
    });

    expect(auth.estConnecte()).toBe(true);
    expect(auth.role()).toBe('gestionnaire');
    expect(auth.obtenirJeton()).toBe('jeton');

    auth.deconnexion();
    expect(auth.estConnecte()).toBe(false);
    expect(auth.obtenirJeton()).toBeNull();
  });
});
