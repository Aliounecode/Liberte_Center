import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';
import { Devis, Reservation, ReservationCreation, ReservationComptoir } from '../models/reservation';

@Injectable({ providedIn: 'root' })
export class ReservationsService {
  constructor(private http: HttpClient) {}

  creer(donnees: ReservationCreation): Observable<Reservation> {
    return this.http.post<Reservation>(`${API_URL}/reservations`, donnees);
  }

  lister(statut?: string): Observable<Reservation[]> {
    let params = new HttpParams();
    if (statut) params = params.set('statut', statut);
    return this.http.get<Reservation[]>(`${API_URL}/reservations`, { params });
  }

  obtenir(id: number): Observable<Reservation> {
    return this.http.get<Reservation>(`${API_URL}/reservations/${id}`);
  }

  annuler(id: number, motif?: string): Observable<Reservation> {
    return this.http.put<Reservation>(`${API_URL}/reservations/${id}/annuler`, {
      motif_annulation: motif ?? null,
    });
  }

  valider(id: number): Observable<Reservation> {
    return this.http.put<Reservation>(`${API_URL}/reservations/${id}/valider`, {});
  }

  creerComptoir(donnees: ReservationComptoir): Observable<Reservation> {
    return this.http.post<Reservation>(`${API_URL}/reservations/comptoir`, donnees);
  }

  /** Aperçu HT / TVA / TTC d'une location, sans rien enregistrer. */
  devis(p: {
    ids_espaces: number[];
    type_location: string;
    creneau?: string | null;
    date_debut: string;
    date_fin: string;
  }): Observable<Devis> {
    let params = new HttpParams().set('type_location', p.type_location).set('date_debut', p.date_debut).set('date_fin', p.date_fin);
    for (const id of p.ids_espaces) params = params.append('ids_espaces', String(id));
    if (p.creneau) params = params.set('creneau', p.creneau);
    return this.http.get<Devis>(`${API_URL}/reservations/devis`, { params });
  }
}
