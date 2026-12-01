import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';
import { Evenement, Inscription } from '../models/evenement';

@Injectable({ providedIn: 'root' })
export class EvenementsService {
  constructor(private http: HttpClient) {}

  /** Public : événements publiés (à venir / en cours d'abord, puis terminés). */
  lister(inclureTermines = true): Observable<Evenement[]> {
    const params = new HttpParams().set('inclure_termines', String(inclureTermines));
    return this.http.get<Evenement[]>(`${API_URL}/evenements`, { params });
  }

  /** Public : détail d'un événement publié (404 sinon). */
  obtenir(id: number): Observable<Evenement> {
    return this.http.get<Evenement>(`${API_URL}/evenements/${id}`);
  }

  /** Gestion : tous les événements, publiés ou non. */
  listerGestion(): Observable<Evenement[]> {
    return this.http.get<Evenement[]>(`${API_URL}/evenements/gestion`);
  }

  /** Public : inscription sans compte. */
  sInscrire(
    id: number,
    donnees: { nom: string; telephone: string; email?: string | null; nb_places: number; message?: string | null },
  ): Observable<Inscription> {
    return this.http.post<Inscription>(`${API_URL}/evenements/${id}/inscriptions`, donnees);
  }

  creer(donnees: Partial<Evenement>): Observable<Evenement> {
    return this.http.post<Evenement>(`${API_URL}/evenements`, donnees);
  }

  modifier(id: number, donnees: Partial<Evenement>): Observable<Evenement> {
    return this.http.put<Evenement>(`${API_URL}/evenements/${id}`, donnees);
  }

  supprimer(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/evenements/${id}`);
  }

  televerserPhoto(id: number, fichier: File): Observable<Evenement> {
    const form = new FormData();
    form.append('fichier', fichier);
    return this.http.post<Evenement>(`${API_URL}/evenements/${id}/photo`, form);
  }

  retirerPhoto(id: number): Observable<Evenement> {
    return this.http.delete<Evenement>(`${API_URL}/evenements/${id}/photo`);
  }

  listerInscriptions(id: number): Observable<Inscription[]> {
    return this.http.get<Inscription[]>(`${API_URL}/evenements/${id}/inscriptions`);
  }

  supprimerInscription(idEvenement: number, idInscription: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/evenements/${idEvenement}/inscriptions/${idInscription}`);
  }
}
