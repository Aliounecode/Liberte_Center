/** Créneaux horaires et TVA des locations d'espaces (miroir de backend/app/tarification.py). */
export type TypeLocation = 'demi_journee' | 'journee' | 'mois';
export type Creneau = 'matin' | 'apres_midi';
/** Choix proposé au client : combine type de location et créneau. */
export type ChoixCreneau = 'journee' | 'matin' | 'apres_midi' | 'mois';

export const TAUX_TVA = 0.18;

export const CHOIX_CRENEAUX: { cle: ChoixCreneau; titre: string; horaires: string }[] = [
  { cle: 'journee', titre: 'Journée entière', horaires: '09h–18h' },
  { cle: 'matin', titre: 'Matin', horaires: '09h–13h' },
  { cle: 'apres_midi', titre: 'Après-midi', horaires: '14h–18h' },
  { cle: 'mois', titre: 'Au mois', horaires: '09h–18h' },
];

/** Transforme le choix du client en champs attendus par l'API. */
export function versApi(choix: ChoixCreneau): { type_location: TypeLocation; creneau: Creneau | null } {
  if (choix === 'matin' || choix === 'apres_midi') return { type_location: 'demi_journee', creneau: choix };
  return { type_location: choix, creneau: null };
}

/** 'HH:MM:SS' → '9h' ou '13h30'. */
export function formaterHeure(heure?: string | null): string {
  if (!heure) return '';
  const [h, m] = heure.split(':');
  return `${Number(h)}h${m && m !== '00' ? m : ''}`;
}

/** « 09h–13h » à partir des heures de l'API. */
export function plageHoraire(debut?: string | null, fin?: string | null): string {
  if (!debut || !fin) return '';
  const deux = (v: string) => v.slice(0, 2) + 'h' + (v.slice(3, 5) !== '00' ? v.slice(3, 5) : '');
  return `${deux(debut)}–${deux(fin)}`;
}

/** « Matin · 09h–13h », « Journée entière · 09h–18h »… */
export function libelleCreneau(
  type: TypeLocation | string,
  creneau?: string | null,
  debut?: string | null,
  fin?: string | null,
): string {
  const titre =
    type === 'demi_journee' ? (creneau === 'apres_midi' ? 'Après-midi' : 'Matin') : type === 'mois' ? 'Au mois' : 'Journée entière';
  const plage = plageHoraire(debut, fin);
  return plage ? `${titre} · ${plage}` : titre;
}

/** Montant TTC à partir d'un HT (même arrondi que le backend : à l'unité). */
export function ttc(ht?: number | null): number | null {
  return ht == null ? null : Math.round(ht) + Math.round(Math.round(ht) * TAUX_TVA);
}
