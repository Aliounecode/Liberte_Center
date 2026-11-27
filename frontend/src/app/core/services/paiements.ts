import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';

export interface Paiement {
  id_paiement: number;
  id_reservation: number;
  montant: number;
  mode_paiement: string;
  type_paiement: string;
  statut: string;
  reference?: string | null;
  date_paiement?: string | null;
}

export interface EtatFinancier {
  id_reservation: number;
  montant_total: number;
  montant_acompte_attendu: number;
  montant_paye: number;
  montant_restant: number;
  est_solde: boolean;
  acompte_verse: boolean;
  paiements: Paiement[];
}

export interface PaiementCreation {
  id_reservation: number;
  montant: number;
  mode_paiement: 'wave' | 'orange_money' | 'free_money' | 'especes' | 'virement';
  type_paiement: 'acompte' | 'solde' | 'total';
  reference?: string | null;
}

@Injectable({ providedIn: 'root' })
export class PaiementsService {
  constructor(private http: HttpClient) {}

  enregistrer(donnees: PaiementCreation): Observable<Paiement> {
    return this.http.post<Paiement>(`${API_URL}/paiements`, donnees);
  }

  etatFinancier(idReservation: number): Observable<EtatFinancier> {
    return this.http.get<EtatFinancier>(`${API_URL}/paiements/reservation/${idReservation}`);
  }
}
