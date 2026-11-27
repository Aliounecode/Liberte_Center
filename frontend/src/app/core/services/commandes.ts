import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';

export interface LigneCommande {
  id_produit: number;
  nom_produit: string;
  quantite: number;
  prix_unitaire: number;
  sous_total: number;
}

export interface Commande {
  id_commande: number;
  id_client?: number | null;
  id_vendeur: number;
  client_nom?: string | null;
  vendeur_nom?: string | null;
  date_commande?: string | null;
  montant_total: number;
  statut: string;
  mode_paiement?: string | null;
  notes?: string | null;
  lignes: LigneCommande[];
}

export interface CommandeCreation {
  id_client?: number | null;
  lignes: { id_produit: number; quantite: number }[];
  mode_paiement?: string | null;
  notes?: string | null;
  client_nom?: string | null;
}

@Injectable({ providedIn: 'root' })
export class CommandesService {
  constructor(private http: HttpClient) {}

  creer(donnees: CommandeCreation): Observable<Commande> {
    return this.http.post<Commande>(`${API_URL}/commandes`, donnees);
  }

  lister(statut?: string): Observable<Commande[]> {
    let params = new HttpParams();
    if (statut) params = params.set('statut', statut);
    return this.http.get<Commande[]>(`${API_URL}/commandes`, { params });
  }

  changerStatut(id: number, statut: string): Observable<Commande> {
    return this.http.put<Commande>(`${API_URL}/commandes/${id}/statut`, { statut });
  }
}
