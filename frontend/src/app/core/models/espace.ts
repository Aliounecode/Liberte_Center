export interface Espace {
  id_espace: number;
  nom: string;
  type: string;
  capacite: number;
  prix_jour: number;
  prix_demi_journee?: number | null;
  prix_mois?: number | null;
  /** Prix TTC (TVA 18 %) calculés par le backend ; les prix ci-dessus sont HORS TAXES. */
  prix_jour_ttc?: number;
  prix_demi_journee_ttc?: number | null;
  prix_mois_ttc?: number | null;
  taux_tva?: number;
  description?: string | null;
  equipements?: string | null;
  disponible: boolean;
  photo_url?: string | null;
  date_creation?: string | null;
}
