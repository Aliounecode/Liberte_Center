import { Component, signal, computed, OnInit } from '@angular/core';
import { DecimalPipe, DatePipe } from '@angular/common';
import { CommandesService, Commande } from '../../../core/services/commandes';

@Component({
  selector: 'app-restaurant-commandes',
  standalone: true,
  imports: [DecimalPipe, DatePipe],
  templateUrl: './commandes.html',
  styleUrl: './commandes.css',
})
export class RestaurantCommandes implements OnInit {
  commandes = signal<Commande[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);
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

  constructor(private commandesService: CommandesService) {}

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
        this.erreur.set('Impossible de charger les commandes.');
        this.chargement.set(false);
      },
    });
  }

  changerStatut(id: number, statut: string) {
    this.actionEnCours.set(id);
    this.commandesService.changerStatut(id, statut).subscribe({
      next: () => {
        this.actionEnCours.set(null);
        this.charger();
      },
      error: (err) => {
        this.actionEnCours.set(null);
        this.erreur.set(err?.error?.detail ?? 'Erreur.');
      },
    });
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
