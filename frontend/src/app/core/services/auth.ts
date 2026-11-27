import { Injectable, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { API_URL } from './api.config';
import { Utilisateur, InscriptionClient, JetonReponse, Role } from '../models/utilisateur';

const CLE_JETON = 'lc_token';
const CLE_USER = 'lc_user';

@Injectable({ providedIn: 'root' })
export class AuthService {
  // État réactif avec les signals Angular
  private _utilisateur = signal<Utilisateur | null>(this.chargerUserStocke());

  utilisateur = this._utilisateur.asReadonly();
  estConnecte = computed(() => this._utilisateur() !== null);
  role = computed<Role | null>(() => this._utilisateur()?.role ?? null);

  constructor(private http: HttpClient) {}

  // --- Inscription (client) ---
  inscription(donnees: InscriptionClient): Observable<JetonReponse> {
    return this.http
      .post<JetonReponse>(`${API_URL}/auth/inscription`, donnees)
      .pipe(tap((rep) => this.enregistrerSession(rep)));
  }

  // --- Connexion ---
  // FastAPI OAuth2 attend un form-data avec 'username' et 'password'
  login(email: string, motDePasse: string): Observable<JetonReponse> {
    const form = new FormData();
    form.append('username', email);
    form.append('password', motDePasse);
    return this.http
      .post<JetonReponse>(`${API_URL}/auth/login`, form)
      .pipe(tap((rep) => this.enregistrerSession(rep)));
  }

  // --- Déconnexion ---
  deconnexion(): void {
    localStorage.removeItem(CLE_JETON);
    localStorage.removeItem(CLE_USER);
    this._utilisateur.set(null);
  }

  // --- Récupérer le jeton (pour l'intercepteur) ---
  obtenirJeton(): string | null {
    return localStorage.getItem(CLE_JETON);
  }

  // --- Helpers privés ---
  private enregistrerSession(rep: JetonReponse): void {
    localStorage.setItem(CLE_JETON, rep.access_token);
    localStorage.setItem(CLE_USER, JSON.stringify(rep.utilisateur));
    this._utilisateur.set(rep.utilisateur);
  }

  private chargerUserStocke(): Utilisateur | null {
    const brut = localStorage.getItem(CLE_USER);
    return brut ? JSON.parse(brut) : null;
  }
}
