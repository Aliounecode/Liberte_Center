import { Component, signal, computed, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { EspacesService } from '../../../core/services/espaces';
import { ReservationsService } from '../../../core/services/reservations';
import { Espace } from '../../../core/models/espace';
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
  typeLocation = signal<'demi_journee' | 'journee' | 'mois'>('journee');

  aujourdhui = new Date().toISOString().split('T')[0];

  duree = computed(() => {
    const deb = this.dateDebut();
    const fin = this.dateFin();
    if (!deb || !fin) return 0;
    const d1 = new Date(deb);
    const d2 = new Date(fin);
    const jours = Math.floor((d2.getTime() - d1.getTime()) / 86400000) + 1;
    if (jours < 1) return 0;
    if (this.typeLocation() === 'mois') return Math.max(Math.round(jours / 30), 1);
    return jours;
  });

  montantTotal = computed(() => {
    const e = this.espace();
    if (!e || this.duree() === 0) return 0;
    let prix = 0;
    if (this.typeLocation() === 'demi_journee') prix = e.prix_demi_journee ?? 0;
    else if (this.typeLocation() === 'journee') prix = e.prix_jour;
    else prix = e.prix_mois ?? 0;
    return prix * this.duree();
  });

  acompte = computed(() => Math.round(this.montantTotal() * 0.6));

  // La demi-journée se paie en totalité (pas d'acompte)
  paiementTotal = computed(() => this.typeLocation() === 'demi_journee');

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private espacesService: EspacesService,
    private reservationsService: ReservationsService,
    private notifications: NotificationsService,
  ) {}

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

  changerType(t: 'demi_journee' | 'journee' | 'mois') {
    this.typeLocation.set(t);
  }

  reserver() {
    this.erreur.set(null);
    const e = this.espace();
    if (!e) return;
    if (!this.dateDebut() || !this.dateFin()) {
      this.erreur.set('Veuillez choisir les dates.');
      return;
    }
    if (this.duree() === 0) {
      this.erreur.set('La date de fin doit être après la date de début.');
      return;
    }
    if (this.typeLocation() === 'mois' && !e.prix_mois) {
      this.erreur.set("Cet espace n'est pas disponible en location mensuelle.");
      return;
    }
    if (this.typeLocation() === 'demi_journee' && !e.prix_demi_journee) {
      this.erreur.set("Cet espace n'est pas disponible en demi-journée.");
      return;
    }

    this.envoi.set(true);
    this.reservationsService
      .creer({
        date_debut: this.dateDebut(),
        date_fin: this.dateFin(),
        type_location: this.typeLocation(),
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
