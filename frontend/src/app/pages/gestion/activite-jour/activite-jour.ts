import { Component, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { libelleCreneau } from '../../../core/utils/tarification';
import { libelleStatutReservation } from '../../../core/utils/statuts';
import { Icone } from '../../../shared/icone/icone';
import { StatistiquesService, ActiviteJour } from '../../../core/services/statistiques';

@Component({
  selector: 'app-activite-jour',
  standalone: true,
  imports: [DecimalPipe, FormsModule, Icone],
  templateUrl: './activite-jour.html',
  styleUrl: './activite-jour.css',
})
export class GestionActiviteJour {
  libelleCreneau = libelleCreneau;
  jour = signal<string>(new Date().toISOString().split('T')[0]); // aujourd'hui par défaut
  data = signal<ActiviteJour | null>(null);
  chargement = signal(false);
  erreur = signal<string | null>(null);
  rechercheFaite = signal(false);

  constructor(private statsService: StatistiquesService) {
    // Charger automatiquement la journée d'aujourd'hui au démarrage
    this.rechercher();
  }

  rechercher() {
    if (!this.jour()) {
      this.erreur.set('Veuillez choisir une date.');
      return;
    }
    this.chargement.set(true);
    this.erreur.set(null);
    this.statsService.activiteJour(this.jour()).subscribe({
      next: (d) => {
        this.data.set(d);
        this.chargement.set(false);
        this.rechercheFaite.set(true);
      },
      error: () => {
        this.erreur.set("Impossible de charger l'activité.");
        this.chargement.set(false);
      },
    });
  }

  libelleType(type: string): string {
    const map: Record<string, string> = {
      demi_journee: 'Demi-journée',
      journee: 'Journée',
      mois: 'Mensuel',
    };
    return map[type] ?? type;
  }
  libelleStatut(statut: string): string {
    return libelleStatutReservation(statut, true);
  }
  libelleMode(mode: string): string {
    const map: Record<string, string> = {
      wave: 'Wave',
      orange_money: 'Orange Money',
      free_money: 'Free Money',
      especes: 'Espèces',
      virement: 'Virement',
    };
    return map[mode] ?? mode;
  }
}
