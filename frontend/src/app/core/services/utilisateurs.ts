import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';
import { Utilisateur, Role } from '../models/utilisateur';

export interface CreationUtilisateur {
  nom: string;
  prenom: string;
  email: string;
  mot_de_passe: string;
  telephone?: string | null;
  role: Role;
}

@Injectable({ providedIn: 'root' })
export class UtilisateursService {
  constructor(private http: HttpClient) {}

  lister(filtres?: { role?: string; actif?: boolean }): Observable<Utilisateur[]> {
    let params = new HttpParams();
    if (filtres?.role) params = params.set('role', filtres.role);
    if (filtres?.actif !== undefined) params = params.set('actif', String(filtres.actif));
    return this.http.get<Utilisateur[]>(`${API_URL}/utilisateurs`, { params });
  }

  creer(donnees: CreationUtilisateur): Observable<Utilisateur> {
    return this.http.post<Utilisateur>(`${API_URL}/utilisateurs`, donnees);
  }

  modifier(id: number, donnees: Partial<Utilisateur>): Observable<Utilisateur> {
    return this.http.put<Utilisateur>(`${API_URL}/utilisateurs/${id}`, donnees);
  }
  obtenir(id: number): Observable<any> {
    return this.http.get<any>(`${API_URL}/utilisateurs/${id}`);
  }

  supprimer(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/utilisateurs/${id}`);
  }

  changerStatut(id: number, actif: boolean): Observable<Utilisateur> {
    const params = new HttpParams().set('actif', String(actif));
    return this.http.put<Utilisateur>(`${API_URL}/utilisateurs/${id}/statut`, {}, { params });
  }
}
