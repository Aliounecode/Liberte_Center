export interface EspaceResume {
  id_espace: number;
  nom: string;
  type: string;
}

export interface Reservation {
  id_reservation: number;
  id_client: number;
  id_gestionnaire?: number | null;
  client_nom?: string | null;
  client_telephone?: string | null;
  client_compte_nom?: string | null;
  gestionnaire_nom?: string | null;
  date_debut: string;
  date_fin: string;
  type_location: 'demi_journee' | 'journee' | 'mois';
  creneau?: 'matin' | 'apres_midi' | null;
  heure_debut?: string | null;
  heure_fin?: string | null;
  statut: 'en_attente' | 'validee' | 'confirmee' | 'annulee' | 'terminee';
  montant_ht: number;
  montant_tva: number;
  /** TTC : le montant réellement dû. */
  montant_total: number;
  montant_acompte?: number | null;
  date_creation?: string | null;
  date_validation?: string | null;
  motif_annulation?: string | null;
  espaces: EspaceResume[];
}

export interface ReservationCreation {
  date_debut: string;
  date_fin: string;
  type_location: 'demi_journee' | 'journee' | 'mois';
  creneau?: 'matin' | 'apres_midi' | null;
  ids_espaces: number[];
}

export interface ReservationComptoir {
  id_client?: number | null;
  client_nom?: string | null;
  client_telephone?: string | null;
  date_debut: string;
  date_fin: string;
  type_location: 'demi_journee' | 'journee' | 'mois';
  creneau?: 'matin' | 'apres_midi' | null;
  ids_espaces: number[];
}

export interface Devis {
  type_location: string;
  creneau: string | null;
  heure_debut: string;
  heure_fin: string;
  nb_unites: number;
  montant_ht: number;
  taux_tva: number;
  montant_tva: number;
  montant_ttc: number;
  montant_acompte: number;
}
