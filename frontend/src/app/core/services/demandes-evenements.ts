import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';
import { DemandeEvenement, DisponibiliteDemande } from '../models/evenement';

export type CreationDemande = Pick<
  DemandeEvenement,
  'titre' | 'type' | 'description' | 'date_souhaitee' | 'nb_invites' | 'telephone'
> &
  Partial<Pick<DemandeEvenement, 'date_alternative' | 'heure_debut' | 'heure_fin' | 'budget' | 'besoins'>>;

@Injectable({ providedIn: 'root' })
export class DemandesEvenementsService {
  constructor(private http: HttpClient) {}

  // --- Client
  creer(donnees: CreationDemande): Observable<DemandeEvenement> {
    return this.http.post<DemandeEvenement>(`${API_URL}/demandes-evenements`, donnees);
  }

  mesDemandes(): Observable<DemandeEvenement[]> {
    return this.http.get<DemandeEvenement[]>(`${API_URL}/demandes-evenements/mes-demandes`);
  }

  annuler(id: number): Observable<DemandeEvenement> {
    return this.http.put<DemandeEvenement>(`${API_URL}/demandes-evenements/${id}/annuler`, {});
  }

  // --- Direction
  lister(statut?: string): Observable<DemandeEvenement[]> {
    let params = new HttpParams();
    if (statut) params = params.set('statut', statut);
    return this.http.get<DemandeEvenement[]>(`${API_URL}/demandes-evenements`, { params });
  }

  disponibilite(id: number): Observable<DisponibiliteDemande> {
    return this.http.get<DisponibiliteDemande>(`${API_URL}/demandes-evenements/${id}/disponibilite`);
  }

  traiter(
    id: number,
    donnees: { statut: 'acceptee' | 'refusee'; reponse_direction?: string | null; montant_propose?: number | null; id_espace?: number | null },
  ): Observable<DemandeEvenement> {
    return this.http.put<DemandeEvenement>(`${API_URL}/demandes-evenements/${id}/traiter`, donnees);
  }
}
