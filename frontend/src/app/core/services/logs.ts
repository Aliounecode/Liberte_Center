import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';

export interface Log {
  id_log: number;
  id_utilisateur?: number | null;
  nom_utilisateur?: string | null;
  action: string;
  cible_type?: string | null;
  cible_id?: number | null;
  details?: string | null;
  date_action?: string | null;
}

@Injectable({ providedIn: 'root' })
export class LogsService {
  constructor(private http: HttpClient) {}

  lister(filtres?: { action?: string; limite?: number }): Observable<Log[]> {
    let params = new HttpParams();
    if (filtres?.action) params = params.set('action', filtres.action);
    if (filtres?.limite) params = params.set('limite', String(filtres.limite));
    return this.http.get<Log[]>(`${API_URL}/logs`, { params });
  }
}
