import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';

export interface Niveau {
  cle: string;
  nom: string;
  reduction: number;
  prochain_seuil: number | null;
}

export interface PointHistorique {
  points: number;
  motif: string;
  date: string | null;
}

export interface MesPoints {
  points: number;
  niveau: Niveau;
  historique: PointHistorique[];
}

export interface ClientFidelite {
  id_utilisateur: number;
  prenom: string;
  nom: string;
  points: number;
  niveau: string;
}

@Injectable({ providedIn: 'root' })
export class FideliteService {
  constructor(private http: HttpClient) {}

  mesPoints(): Observable<MesPoints> {
    return this.http.get<MesPoints>(`${API_URL}/fidelite/mes-points`);
  }

  classementClients(): Observable<{ clients: ClientFidelite[] }> {
    return this.http.get<{ clients: ClientFidelite[] }>(`${API_URL}/fidelite/clients`);
  }
}
