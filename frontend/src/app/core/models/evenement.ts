export type TypeEvenement =
  | 'atelier_creatif'
  | 'evenement_prive'
  | 'experience_vr'
  | 'conference'
  | 'formation'
  | 'networking'
  | 'autre';

export type StatutEvenement = 'a_venir' | 'en_cours' | 'terminee';

export const TYPES_EVENEMENT: { valeur: TypeEvenement; libelle: string }[] = [
  { valeur: 'atelier_creatif', libelle: 'Atelier créatif' },
  { valeur: 'experience_vr', libelle: 'Expérience VR' },
  { valeur: 'evenement_prive', libelle: 'Événement privé' },
  { valeur: 'conference', libelle: 'Conférence' },
  { valeur: 'formation', libelle: 'Formation' },
  { valeur: 'networking', libelle: 'Networking' },
  { valeur: 'autre', libelle: 'Autre' },
];

export function libelleTypeEvenement(type: string): string {
  return TYPES_EVENEMENT.find((t) => t.valeur === type)?.libelle ?? type;
}

/** Événement publié par la direction (visible sur la landing page). */
export interface Evenement {
  id_evenement: number;
  titre: string;
  type: TypeEvenement;
  description: string | null;
  date_debut: string;
  date_fin: string;
  lieu: string | null;
  id_espace: number | null;
  prix: number;
  places_max: number | null;
  modalites: string | null;
  inscription_ouverte: boolean;
  publie: boolean;
  photo_url: string | null;
  places_prises: number;
  places_restantes: number | null;
  /** Calculé par le backend : 'terminee' une fois la date de fin passée. */
  statut: StatutEvenement;
}

export interface Inscription {
  id_inscription: number;
  id_evenement: number;
  nom: string;
  telephone: string;
  email: string | null;
  nb_places: number;
  message: string | null;
  date_creation: string;
}

export type StatutDemande = 'en_attente' | 'acceptee' | 'refusee' | 'annulee';

/** Demande d'événement sur mesure faite par un client. */
export interface DemandeEvenement {
  id_demande: number;
  id_client: number;
  client_nom: string | null;
  titre: string;
  type: TypeEvenement;
  description: string;
  date_souhaitee: string;
  date_alternative: string | null;
  heure_debut: string | null;
  heure_fin: string | null;
  nb_invites: number;
  budget: number | null;
  besoins: string | null;
  telephone: string;
  statut: StatutDemande;
  reponse_direction: string | null;
  montant_propose: number | null;
  id_espace: number | null;
  date_traitement: string | null;
  date_creation: string;
}

export interface DisponibiliteDemande {
  date: string;
  nb_invites: number;
  espaces: { id_espace: number; nom: string; type: string; capacite: number; libre: boolean; assez_grand: boolean }[];
  evenements_ce_jour: { id_evenement: number; titre: string; date_debut: string; date_fin: string }[];
  nb_reservations_ce_jour: number;
}
