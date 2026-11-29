import { Component, signal, computed, OnInit } from '@angular/core';
import { DecimalPipe, DatePipe } from '@angular/common';
import { Icone } from '../../../shared/icone/icone';
import { NotificationsService } from '../../../core/services/notifications';
import { CommandesService, Commande } from '../../../core/services/commandes';

@Component({
  selector: 'app-restaurant-commandes',
  standalone: true,
  imports: [DecimalPipe, DatePipe, Icone],
  templateUrl: './commandes.html',
})
export class RestaurantCommandes implements OnInit {
  commandes = signal<Commande[]>([]);
  chargement = signal(true);
  actionEnCours = signal<number | null>(null);
  filtre = signal<string>('actives');

  filtrees = computed(() => {
    const f = this.filtre();
    const all = this.commandes();
    if (f === 'actives')
      return all.filter((c) => c.statut === 'en_preparation' || c.statut === 'prete');
    if (f === 'toutes') return all;
    return all.filter((c) => c.statut === f);
  });

  constructor(
    private commandesService: CommandesService,
    private notifications: NotificationsService,
  ) {}

  ngOnInit() {
    this.charger();
  }

  charger() {
    this.chargement.set(true);
    this.commandesService.lister().subscribe({
      next: (data) => {
        this.commandes.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.notifications.erreur('Impossible de charger les commandes.');
        this.chargement.set(false);
      },
    });
  }

  async changerStatut(id: number, statut: string) {
    if (
      statut === 'annulee' &&
      !(await this.notifications.confirmer({
        titre: `Annuler la commande #${id} ?`,
        message: 'Le stock des produits sera remis à jour.',
        confirmer: 'Annuler la commande',
        annuler: 'Garder',
        danger: true,
      }))
    )
      return;
    this.actionEnCours.set(id);
    this.commandesService.changerStatut(id, statut).subscribe({
      next: () => {
        this.actionEnCours.set(null);
        this.notifications.succes(`Commande #${id} : ${this.libelleStatut(statut).toLowerCase()}`);
        this.charger();
      },
      error: (err) => {
        this.actionEnCours.set(null);
        this.notifications.erreur(err?.error?.detail ?? 'Le statut n\'a pas pu être modifié.');
      },
    });
  }

  nombre(statut: string): number {
    return this.commandes().filter((c) => c.statut === statut).length;
  }

  libelleStatut(s: string): string {
    const map: Record<string, string> = {
      en_preparation: 'En préparation',
      prete: 'Prête',
      servie: 'Servie',
      annulee: 'Annulée',
    };
    return map[s] ?? s;
  }
}
