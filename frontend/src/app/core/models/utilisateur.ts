export type Role = 'client' | 'gestionnaire' | 'vendeur' | 'admin';

export interface Utilisateur {
  id_utilisateur: number;
  nom: string;
  prenom: string;
  email: string;
  telephone?: string | null;
  role: Role;
  actif: boolean;
  date_inscription?: string | null;
}

export interface InscriptionClient {
  nom: string;
  prenom: string;
  email: string;
  mot_de_passe: string;
  telephone?: string | null;
}

export interface JetonReponse {
  access_token: string;
  token_type: string;
  utilisateur: Utilisateur;
}
