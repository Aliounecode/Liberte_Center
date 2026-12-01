import { Injectable, signal } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { API_URL } from './api.config';

export type ModePaiement = 'wave' | 'orange_money' | 'free_money' | 'especes' | 'virement';
export type ModeMobile = 'wave' | 'orange_money';
export type TypePaiement = 'acompte' | 'solde' | 'total';
export type StatutPaiement = 'en_verification' | 'confirme' | 'rejete';

export interface Paiement {
  id_paiement: number;
  id_reservation: number;
  montant: number;
  mode_paiement: string;
  type_paiement: string;
  statut: StatutPaiement | string;
  reference?: string | null;
  telephone_payeur?: string | null;
  date_paiement?: string | null;
  date_verification?: string | null;
  motif_rejet?: string | null;
}

/** Paiement enrichi pour l'écran « À vérifier » du gestionnaire. */
export interface PaiementAVerifier extends Paiement {
  client_nom?: string | null;
  client_telephone?: string | null;
  montant_reservation_ttc: number;
  statut_reservation: string;
}

export interface EtatFinancier {
  id_reservation: number;
  montant_total: number;
  montant_acompte_attendu: number;
  montant_paye: number;
  /** Déclaré par le client, pas encore vérifié. */
  montant_en_verification: number;
  montant_restant: number;
  est_solde: boolean;
  acompte_verse: boolean;
  paiements: Paiement[];
}

export interface MoyenPaiement {
  mode_paiement: ModeMobile;
  libelle: string;
  /** Numéro du gérant ; null tant que le service n'est pas configuré. */
  numero: string | null;
  titulaire: string;
}

export interface PaiementCreation {
  id_reservation: number;
  montant: number;
  mode_paiement: ModePaiement;
  type_paiement: TypePaiement;
  reference?: string | null;
}

export interface PaiementDeclaration {
  id_reservation: number;
  montant: number;
  mode_paiement: ModeMobile;
  type_paiement: TypePaiement;
  reference: string;
  telephone_payeur: string;
}

export interface VerificationPaiement {
  accepte: boolean;
  montant_recu?: number | null;
  motif_rejet?: string | null;
}

@Injectable({ providedIn: 'root' })
export class PaiementsService {
  constructor(private http: HttpClient) {}

  /** Nombre de paiements à vérifier (badge de la navigation gestion). */
  readonly nbAVerifier = signal(0);

  // --- Gestionnaire : enregistrement direct (espèces, etc.)
  enregistrer(donnees: PaiementCreation): Observable<Paiement> {
    return this.http.post<Paiement>(`${API_URL}/paiements`, donnees);
  }

  aVerifier(statut: StatutPaiement | 'tous' = 'en_verification'): Observable<PaiementAVerifier[]> {
    const params = new HttpParams().set('statut', statut);
    return this.http
      .get<PaiementAVerifier[]>(`${API_URL}/paiements/a-verifier`, { params })
      .pipe(tap((l) => statut === 'en_verification' && this.nbAVerifier.set(l.length)));
  }

  rafraichirCompteur(): void {
    this.aVerifier('en_verification').subscribe({ error: () => undefined });
  }

  verifier(id: number, donnees: VerificationPaiement): Observable<Paiement> {
    return this.http.put<Paiement>(`${API_URL}/paiements/${id}/verifier`, donnees);
  }

  // --- Client : moyens de paiement et déclaration
  moyens(): Observable<MoyenPaiement[]> {
    return this.http.get<MoyenPaiement[]>(`${API_URL}/paiements/moyens`);
  }

  declarer(donnees: PaiementDeclaration): Observable<Paiement> {
    return this.http.post<Paiement>(`${API_URL}/paiements/declarer`, donnees);
  }

  etatFinancier(idReservation: number): Observable<EtatFinancier> {
    return this.http.get<EtatFinancier>(`${API_URL}/paiements/reservation/${idReservation}`);
  }
}
