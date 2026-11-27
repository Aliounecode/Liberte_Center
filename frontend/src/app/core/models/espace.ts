export interface Espace {
  id_espace: number;
  nom: string;
  type: string;
  capacite: number;
  prix_jour: number;
  prix_demi_journee?: number | null;
  prix_mois?: number | null;
  description?: string | null;
  equipements?: string | null;
  disponible: boolean;
  photo_url?: string | null;
  date_creation?: string | null;
}
