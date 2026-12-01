import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';

export interface StatProduit {
  nom: string;
  categorie: string;
  quantite_vendue: number;
  chiffre_affaires: number;
}
export interface StatEspace {
  nom: string;
  nb_reservations: number;
  revenus: number;
}
export interface StatType {
  type: string;
  nombre: number;
}
export interface StatJour {
  jour: number;
  nombre: number;
}
export interface ActiviteJour {
  date: string;
  synthese: {
    nb_reservations: number;
    nb_paiements: number;
    total_encaisse: number;
  };
  reservations: {
    id_reservation: number;
    statut: string;
    montant_total: number;
    type_location: string;
    creneau?: string | null;
    heure_debut?: string | null;
    heure_fin?: string | null;
    montant_ht?: number;
    montant_tva?: number;
    client: string;
    heure: string;
  }[];
  paiements: {
    id_paiement: number;
    montant: number;
    mode_paiement: string;
    type_paiement: string;
    id_reservation: number;
    heure: string;
  }[];
}

@Injectable({ providedIn: 'root' })
export class StatistiquesService {
  constructor(private http: HttpClient) {}

  produits(): Observable<{ produits: StatProduit[] }> {
    return this.http.get<{ produits: StatProduit[] }>(`${API_URL}/statistiques/produits`);
  }
  espaces(): Observable<{ espaces: StatEspace[]; types_location: StatType[] }> {
    return this.http.get<{ espaces: StatEspace[]; types_location: StatType[] }>(
      `${API_URL}/statistiques/espaces`,
    );
  }
  activite(): Observable<{ reservations_par_jour: StatJour[]; commandes_par_jour: StatJour[] }> {
    return this.http.get<{ reservations_par_jour: StatJour[]; commandes_par_jour: StatJour[] }>(
      `${API_URL}/statistiques/activite`,
    );
  }
  activiteJour(jour: string): Observable<ActiviteJour> {
    return this.http.get<ActiviteJour>(`${API_URL}/statistiques/activite-jour?jour=${jour}`);
  }
}
