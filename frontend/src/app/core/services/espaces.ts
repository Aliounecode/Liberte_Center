import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';
import { Espace } from '../models/espace';

@Injectable({ providedIn: 'root' })
export class EspacesService {
  constructor(private http: HttpClient) {}

  lister(filtres?: { disponible?: boolean; type?: string }): Observable<Espace[]> {
    let params = new HttpParams();
    if (filtres?.disponible !== undefined)
      params = params.set('disponible', String(filtres.disponible));
    if (filtres?.type) params = params.set('type', filtres.type);
    return this.http.get<Espace[]>(`${API_URL}/espaces`, { params });
  }

  obtenir(id: number): Observable<Espace> {
    return this.http.get<Espace>(`${API_URL}/espaces/${id}`);
  }

  creer(donnees: Partial<Espace>): Observable<Espace> {
    return this.http.post<Espace>(`${API_URL}/espaces`, donnees);
  }

  modifier(id: number, donnees: Partial<Espace>): Observable<Espace> {
    return this.http.put<Espace>(`${API_URL}/espaces/${id}`, donnees);
  }

  supprimer(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/espaces/${id}`);
  }

  /** Téléverse (ou remplace) la photo sur Cloudinary via le backend. */
  televerserPhoto(id: number, fichier: File): Observable<Espace> {
    const form = new FormData();
    form.append('fichier', fichier);
    return this.http.post<Espace>(`${API_URL}/espaces/${id}/photo`, form);
  }

  retirerPhoto(id: number): Observable<Espace> {
    return this.http.delete<Espace>(`${API_URL}/espaces/${id}/photo`);
  }
}
