import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { Evenement } from '../../core/models/evenement';
import { EvenementsService } from '../../core/services/evenements';
import { CarteEvenement } from '../carte-evenement/carte-evenement';
import { Icone } from '../icone/icone';
import { ModaleInscription } from '../modale-inscription/modale-inscription';

/**
 * Liste des événements de Liberté Center : à venir / en cours en premier,
 * terminés repliés dessous. Gère aussi la modale de participation.
 * Utilisé sur la landing page (public) et dans l'espace client.
 */
@Component({
  selector: 'app-evenements-publics',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [CarteEvenement, ModaleInscription, Icone],
  templateUrl: './evenements-publics.html',
  styleUrl: './evenements-publics.css',
})
export class EvenementsPublics implements OnInit {
  private service = inject(EvenementsService);

  evenements = signal<Evenement[]>([]);
  chargement = signal(true);
  erreur = signal(false);
  termineVisible = signal(false);
  choisi = signal<Evenement | null>(null);

  actifs = computed(() => this.evenements().filter((e) => e.statut !== 'terminee'));
  termines = computed(() => this.evenements().filter((e) => e.statut === 'terminee'));

  ngOnInit(): void {
    this.charger();
  }

  charger(): void {
    this.service.lister(true).subscribe({
      next: (data) => {
        this.evenements.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set(true);
        this.chargement.set(false);
      },
    });
  }
}
