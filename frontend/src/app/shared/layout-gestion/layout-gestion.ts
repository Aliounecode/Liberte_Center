import { Component, OnInit, computed, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { PaiementsService } from '../../core/services/paiements';
import { GroupeNav, ShellPersonnel } from '../shell-personnel/shell-personnel';

@Component({
  selector: 'app-layout-gestion',
  standalone: true,
  imports: [RouterOutlet, ShellPersonnel],
  templateUrl: './layout-gestion.html',
})
export class LayoutGestion implements OnInit {
  private paiements = inject(PaiementsService);

  ngOnInit() {
    this.paiements.rafraichirCompteur();
  }

  groupes = computed<GroupeNav[]>(() => [
    {
      titre: 'Pilotage',
      liens: [
        { chemin: '/gestion/dashboard', libelle: 'Tableau de bord', icone: 'tableau' },
        { chemin: '/gestion/reservations', libelle: 'Réservations', icone: 'calendrier' },
        { chemin: '/gestion/paiements', libelle: 'Paiements', icone: 'carte', compteur: this.paiements.nbAVerifier() },
        { chemin: '/gestion/statistiques', libelle: 'Statistiques', icone: 'graphique' },
        { chemin: '/gestion/fidelite', libelle: 'Fidélité', icone: 'trophee' },
        { chemin: '/gestion/activite-jour', libelle: 'Activité du jour', icone: 'horloge' },
      ],
    },
    {
      titre: 'Configuration',
      liens: [
        { chemin: '/gestion/espaces', libelle: 'Espaces', icone: 'batiment' },
        { chemin: '/gestion/evenements', libelle: 'Événements', icone: 'etincelle' },
        { chemin: '/gestion/demandes-evenements', libelle: 'Demandes sur mesure', icone: 'liste' },
      ],
    },
  ]);
}
