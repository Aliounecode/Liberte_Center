/** Libellés des statuts de réservation et de paiement, partagés par toutes les pages. */
export const LIBELLES_STATUT_RESERVATION: Record<string, string> = {
  en_attente: 'En attente de validation',
  validee: 'Validée · paiement attendu',
  confirmee: 'Confirmée',
  annulee: 'Annulée',
  terminee: 'Terminée',
};

export const LIBELLES_STATUT_RESERVATION_COURTS: Record<string, string> = {
  en_attente: 'En attente',
  validee: 'Validée',
  confirmee: 'Confirmée',
  annulee: 'Annulée',
  terminee: 'Terminée',
};

export function libelleStatutReservation(statut: string, court = false): string {
  const map = court ? LIBELLES_STATUT_RESERVATION_COURTS : LIBELLES_STATUT_RESERVATION;
  return map[statut] ?? statut;
}

export const LIBELLES_STATUT_PAIEMENT: Record<string, string> = {
  en_verification: 'En vérification',
  confirme: 'Reçu',
  rejete: 'Refusé',
};

export function libelleStatutPaiement(statut: string): string {
  return LIBELLES_STATUT_PAIEMENT[statut] ?? statut;
}

export const LIBELLES_MODE_PAIEMENT: Record<string, string> = {
  wave: 'Wave',
  orange_money: 'Orange Money',
  free_money: 'Free Money',
  especes: 'Espèces',
  virement: 'Virement',
};

export function libelleModePaiement(mode: string): string {
  return LIBELLES_MODE_PAIEMENT[mode] ?? mode;
}
