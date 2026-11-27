import { Component, signal, OnInit } from '@angular/core';
import { DecimalPipe, DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ReservationsService } from '../../../core/services/reservations';
import { Reservation } from '../../../core/models/reservation';

@Component({
  selector: 'app-mes-reservations',
  standalone: true,
  imports: [DecimalPipe, DatePipe, RouterLink],
  templateUrl: './mes-reservations.html',
  styleUrl: './mes-reservations.css',
})
export class MesReservations implements OnInit {
  reservations = signal<Reservation[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  // Pour la confirmation d'annulation
  annulationEnCours = signal<number | null>(null);

  constructor(private reservationsService: ReservationsService) {}

  ngOnInit() {
    this.charger();
  }

  charger() {
    this.chargement.set(true);
    this.reservationsService.lister().subscribe({
      next: (data) => {
        this.reservations.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger vos réservations.');
        this.chargement.set(false);
      },
    });
  }

  annuler(id: number) {
    this.annulationEnCours.set(id);
    this.reservationsService.annuler(id, 'Annulée par le client').subscribe({
      next: () => {
        this.annulationEnCours.set(null);
        this.charger(); // recharger la liste
      },
      error: (err) => {
        this.annulationEnCours.set(null);
        this.erreur.set(err?.error?.detail ?? "Impossible d'annuler cette réservation.");
      },
    });
  }

  // Libellé lisible du statut
  libelleStatut(statut: string): string {
    const map: Record<string, string> = {
      en_attente: 'En attente',
      validee: 'Validée',
      annulee: 'Annulée',
      terminee: 'Terminée',
    };
    return map[statut] ?? statut;
  }

  // Libellé du type de location
  libelleType(type: string): string {
    const map: Record<string, string> = {
      demi_journee: 'Demi-journée',
      journee: 'Journée',
      mois: 'Mensuel',
    };
    return map[type] ?? type;
  }
}
