import { Component, signal, OnInit } from '@angular/core';
import { DecimalPipe, DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ReservationsService } from '../../../core/services/reservations';
import { Reservation } from '../../../core/models/reservation';
import { NotificationsService } from '../../../core/services/notifications';
import { Icone } from '../../../shared/icone/icone';

@Component({
  selector: 'app-mes-reservations',
  standalone: true,
  imports: [DecimalPipe, DatePipe, RouterLink, Icone],
  templateUrl: './mes-reservations.html',
  styleUrl: './mes-reservations.css',
})
export class MesReservations implements OnInit {
  reservations = signal<Reservation[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  // Pour la confirmation d'annulation
  annulationEnCours = signal<number | null>(null);

  constructor(
    private reservationsService: ReservationsService,
    private notifications: NotificationsService,
  ) {}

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

  async annuler(id: number) {
    const confirme = await this.notifications.confirmer({
      titre: 'Annuler cette réservation ?',
      message: "Cette action est définitive. Vous pourrez toujours réserver à nouveau.",
      confirmer: 'Annuler la réservation',
      annuler: 'Garder',
      danger: true,
    });
    if (!confirme) return;
    this.annulationEnCours.set(id);
    this.reservationsService.annuler(id, 'Annulée par le client').subscribe({
      next: () => {
        this.annulationEnCours.set(null);
        this.notifications.succes('Réservation annulée.');
        this.charger();
      },
      error: (err) => {
        this.annulationEnCours.set(null);
        this.notifications.erreur(err?.error?.detail ?? "Impossible d'annuler cette réservation.");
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
