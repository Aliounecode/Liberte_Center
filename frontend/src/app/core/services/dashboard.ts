import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';

export interface StatistiquesGenerales {
  total_espaces: number;
  espaces_disponibles: number;
  reservations_en_attente: number;
  reservations_validees: number;
  reservations_confirmees: number;
  paiements_a_verifier: number;
  revenus_reservations: number;
  commandes_du_jour: number;
  revenus_restaurant_du_jour: number;
  total_clients: number;
}

export interface RepartitionStatut {
  statut: string;
  nombre: number;
}

@Injectable({ providedIn: 'root' })
export class DashboardService {
  constructor(private http: HttpClient) {}

  statistiques(): Observable<StatistiquesGenerales> {
    return this.http.get<StatistiquesGenerales>(`${API_URL}/dashboard/statistiques`);
  }

  reservationsParStatut(): Observable<RepartitionStatut[]> {
    return this.http.get<RepartitionStatut[]>(`${API_URL}/dashboard/reservations-par-statut`);
  }
}
