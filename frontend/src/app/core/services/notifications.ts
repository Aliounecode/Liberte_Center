import { Injectable, signal } from '@angular/core';

export type TypeToast = 'succes' | 'erreur' | 'info';

export interface Toast {
  id: number;
  type: TypeToast;
  message: string;
}

export interface OptionsConfirmation {
  titre: string;
  message?: string;
  confirmer?: string;
  annuler?: string;
  danger?: boolean;
}

interface DemandeConfirmation extends OptionsConfirmation {
  resoudre: (valeur: boolean) => void;
}

/**
 * Retours utilisateur :
 *   notifications.succes('Espace enregistré');
 *   notifications.erreur(err?.error?.detail ?? 'Une erreur est survenue');
 *   if (await notifications.confirmer({ titre: 'Supprimer ?', danger: true })) { … }
 */
@Injectable({ providedIn: 'root' })
export class NotificationsService {
  toasts = signal<Toast[]>([]);
  confirmation = signal<DemandeConfirmation | null>(null);
  private compteur = 0;

  succes(message: string): void {
    this.ajouter('succes', message, 3500);
  }
  erreur(message: string): void {
    this.ajouter('erreur', message, 6000);
  }
  info(message: string): void {
    this.ajouter('info', message, 3500);
  }

  fermer(id: number): void {
    this.toasts.update((liste) => liste.filter((t) => t.id !== id));
  }

  confirmer(options: OptionsConfirmation): Promise<boolean> {
    return new Promise((resolve) => {
      this.confirmation.set({
        ...options,
        resoudre: (valeur) => {
          this.confirmation.set(null);
          resolve(valeur);
        },
      });
    });
  }

  private ajouter(type: TypeToast, message: string, duree: number): void {
    const id = ++this.compteur;
    this.toasts.update((liste) => [...liste.slice(-3), { id, type, message }]);
    setTimeout(() => this.fermer(id), duree);
  }
}
