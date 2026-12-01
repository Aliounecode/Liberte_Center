import { Component, signal, effect, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { EspacesService } from '../../../core/services/espaces';
import { ReservationsService } from '../../../core/services/reservations';
import { Espace } from '../../../core/models/espace';
import { Devis } from '../../../core/models/reservation';
import { CHOIX_CRENEAUX, ChoixCreneau, libelleCreneau, versApi } from '../../../core/utils/tarification';
import { NotificationsService } from '../../../core/services/notifications';
import { Icone } from '../../../shared/icone/icone';
import { Image } from '../../../shared/image/image';
import { Motif } from '../../../shared/motif/motif';

@Component({
  selector: 'app-reserver',
  standalone: true,
  imports: [DecimalPipe, FormsModule, RouterLink, Icone, Image, Motif],
  templateUrl: './reserver.html',
  styleUrl: './reserver.css',
})
export class Reserver implements OnInit {
  espace = signal<Espace | null>(null);
  chargement = signal(true);
  envoi = signal(false);
  erreur = signal<string | null>(null);
  succes = signal(false);

  dateDebut = signal('');
  dateFin = signal('');
  choix = signal<ChoixCreneau>('journee');
  creneaux = CHOIX_CRENEAUX;
  libelleCreneau = libelleCreneau;

  aujourdhui = new Date().toISOString().split('T')[0];

  /** Aperçu HT / TVA / TTC calculé par le backend (une seule source de vérité pour les montants). */
  devis = signal<Devis | null>(null);
  calculEnCours = signal(false);
  private numeroCalcul = 0;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private espacesService: EspacesService,
    private reservationsService: ReservationsService,
    private notifications: NotificationsService,
  ) {
    // Recalcule le devis dès que l'espace, le créneau ou les dates changent
    effect(() => {
      const e = this.espace();
      const deb = this.dateDebut();
      const fin = this.dateFin();
      const { type_location, creneau } = versApi(this.choix());
      const numero = ++this.numeroCalcul;
      if (!e || !deb || !fin || fin < deb || !this.disponible(this.choix())) {
        this.devis.set(null);
        return;
      }
      this.calculEnCours.set(true);
      this.reservationsService
        .devis({ ids_espaces: [e.id_espace], type_location, creneau, date_debut: deb, date_fin: fin })
        .subscribe({
          next: (d) => {
            if (numero !== this.numeroCalcul) return;
            this.devis.set(d);
            this.calculEnCours.set(false);
          },
          error: () => {
            if (numero !== this.numeroCalcul) return;
            this.devis.set(null);
            this.calculEnCours.set(false);
          },
        });
    });
  }

  /** Le créneau est-il proposé pour cet espace ? (tarif demi-journée / mois renseigné) */
  disponible(c: ChoixCreneau): boolean {
    const e = this.espace();
    if (!e) return false;
    if (c === 'matin' || c === 'apres_midi') return !!e.prix_demi_journee;
    if (c === 'mois') return !!e.prix_mois;
    return true;
  }

  libelleUnite(): string {
    const c = this.choix();
    return c === 'mois' ? 'mois' : c === 'journee' ? 'jour(s)' : 'demi-journée(s)';
  }

  ngOnInit() {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.espacesService.obtenir(id).subscribe({
      next: (e) => {
        this.espace.set(e);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Espace introuvable.');
        this.chargement.set(false);
      },
    });
  }

  changerCreneau(c: ChoixCreneau) {
    if (this.disponible(c)) this.choix.set(c);
  }

  reserver() {
    this.erreur.set(null);
    const e = this.espace();
    if (!e) return;
    if (!this.dateDebut() || !this.dateFin()) {
      this.erreur.set('Veuillez choisir les dates.');
      return;
    }
    if (this.dateFin() < this.dateDebut()) {
      this.erreur.set('La date de fin doit être après la date de début.');
      return;
    }
    if (!this.disponible(this.choix())) {
      this.erreur.set("Ce créneau n'est pas proposé pour cet espace.");
      return;
    }

    this.envoi.set(true);
    this.reservationsService
      .creer({
        date_debut: this.dateDebut(),
        date_fin: this.dateFin(),
        ...versApi(this.choix()),
        ids_espaces: [e.id_espace],
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.succes.set(true);
          this.notifications.succes('Réservation envoyée, en attente de validation.');
          setTimeout(() => this.router.navigate(['/app/mes-reservations']), 1800);
        },
        error: (err) => {
          this.envoi.set(false);
          const message = err?.error?.detail ?? 'Erreur lors de la réservation.';
          this.erreur.set(message);
          this.notifications.erreur(message);
        },
      });
  }
}
