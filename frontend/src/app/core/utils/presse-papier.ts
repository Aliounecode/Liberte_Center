import { NotificationsService } from '../services/notifications';

/** Copie un texte dans le presse-papier et prévient l'utilisateur. */
export async function copierTexte(texte: string, notifications: NotificationsService, libelle = 'Copié'): Promise<void> {
  try {
    await navigator.clipboard.writeText(texte);
    notifications.succes(`${libelle} dans le presse-papier.`);
  } catch {
    notifications.erreur('Copie impossible : sélectionnez le texte et copiez-le manuellement.');
  }
}
