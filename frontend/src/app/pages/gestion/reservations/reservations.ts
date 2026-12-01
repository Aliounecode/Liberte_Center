import { Component, signal, computed, inject, OnInit } from '@angular/core';
import { DecimalPipe, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ReservationsService } from '../../../core/services/reservations';
import { EspacesService } from '../../../core/services/espaces';
import { Reservation } from '../../../core/models/reservation';
import { Espace } from '../../../core/models/espace';
import { PaiementsService } from '../../../core/services/paiements';
import { FactureService } from '../../../core/services/facture';
import { NotificationsService } from '../../../core/services/notifications';
import { CHOIX_CRENEAUX, ChoixCreneau, libelleCreneau, versApi } from '../../../core/utils/tarification';
import { libelleStatutReservation } from '../../../core/utils/statuts';
import { Icone } from '../../../shared/icone/icone';

@Component({
  selector: 'app-gestion-reservations',
  standalone: true,
  imports: [DecimalPipe, DatePipe, FormsModule, Icone],
  templateUrl: './reservations.html',
  styleUrl: './reservations.css',
})
export class GestionReservations implements OnInit {
  private notifications = inject(NotificationsService);
  reservations = signal<Reservation[]>([]);
  espaces = signal<Espace[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);
  actionEnCours = signal<number | null>(null);
  filtre = signal<string>('en_attente');

  // Modale création comptoir
  modaleOuverte = signal(false);
  envoi = signal(false);
  erreurModale = signal<string | null>(null);

  // Champs du formulaire comptoir
  f = {
    client_nom: '',
    client_telephone: '',
    id_espace: 0,
    date_debut: '',
    date_fin: '',
    choix: 'journee' as ChoixCreneau,
  };
  creneaux = CHOIX_CRENEAUX;
  libelleCreneau = libelleCreneau;
  aujourdhui = new Date().toISOString().split('T')[0];

  filtrees = computed(() => {
    const f = this.filtre();
    if (f === 'tous') return this.reservations();
    return this.reservations().filter((r) => r.statut === f);
  });

  compteurs = computed(() => {
    const all = this.reservations();
    return {
      en_attente: all.filter((r) => r.statut === 'en_attente').length,
      validee: all.filter((r) => r.statut === 'validee').length,
      confirmee: all.filter((r) => r.statut === 'confirmee').length,
      annulee: all.filter((r) => r.statut === 'annulee').length,
      tous: all.length,
    };
  });

  constructor(
    private reservationsService: ReservationsService,
    private espacesService: EspacesService,
    private paiementsService: PaiementsService,
    private factureService: FactureService,
  ) {}

  ngOnInit() {
    this.charger();
    this.espacesService.lister({ disponible: true }).subscribe({
      next: (data) => this.espaces.set(data),
    });
  }

  charger() {
    this.chargement.set(true);
    this.reservationsService.lister().subscribe({
      next: (data) => {
        this.reservations.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger les réservations.');
        this.chargement.set(false);
      },
    });
  }

  changerFiltre(f: string) {
    this.filtre.set(f);
  }

  ouvrirModale() {
    this.f = {
      client_nom: '',
      client_telephone: '',
      id_espace: 0,
      date_debut: '',
      date_fin: '',
      choix: 'journee',
    };
    this.erreurModale.set(null);
    this.modaleOuverte.set(true);
  }
  fermerModale() {
    this.modaleOuverte.set(false);
  }

  creerComptoir() {
    if (!this.f.client_nom || !this.f.id_espace || !this.f.date_debut || !this.f.date_fin) {
      this.erreurModale.set("Veuillez remplir le nom du client, l'espace et les dates.");
      return;
    }
    this.envoi.set(true);
    this.erreurModale.set(null);
    this.reservationsService
      .creerComptoir({
        client_nom: this.f.client_nom,
        client_telephone: this.f.client_telephone || null,
        ids_espaces: [Number(this.f.id_espace)],
        date_debut: this.f.date_debut,
        date_fin: this.f.date_fin,
        ...versApi(this.f.choix),
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.notifications.succes('Réservation créée.');
          this.charger();
          this.fermerModale();
        },
        error: (err) => {
          this.envoi.set(false);
          this.erreurModale.set(err?.error?.detail ?? 'Erreur lors de la création.');
        },
      });
  }

  valider(id: number) {
    this.actionEnCours.set(id);
    this.reservationsService.valider(id).subscribe({
      next: () => {
        this.actionEnCours.set(null);
        this.notifications.succes('Réservation validée.');
        this.charger();
      },
      error: (err) => {
        this.actionEnCours.set(null);
        this.notifications.erreur(err?.error?.detail ?? 'Impossible de valider.');
      },
    });
  }

  annuler(id: number) {
    this.actionEnCours.set(id);
    this.reservationsService.annuler(id, 'Refusée par le gestionnaire').subscribe({
      next: () => {
        this.actionEnCours.set(null);
        this.notifications.succes('Réservation annulée.');
        this.charger();
      },
      error: (err) => {
        this.actionEnCours.set(null);
        this.notifications.erreur(err?.error?.detail ?? "Impossible d'annuler.");
      },
    });
  }

  async confirmerAnnulation(id: number) {
    const ok = await this.notifications.confirmer({
      titre: 'Annuler cette réservation ?',
      message:
        "Le client ne pourra plus l'utiliser. Si un paiement a été reçu, pensez à gérer le remboursement séparément.",
      confirmer: "Annuler la réservation",
      annuler: 'Garder',
      danger: true,
    });
    if (ok) this.annuler(id);
  }

  nomClient(r: Reservation): string {
    if (r.client_nom) return r.client_nom + ' (passage)';
    if (r.client_compte_nom) return r.client_compte_nom;
    return 'Client #' + r.id_client;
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

  genererFacture(resa: Reservation) {
    // On récupère l'état financier avant de générer
    this.paiementsService.etatFinancier(resa.id_reservation).subscribe({
      next: (etat) => {
        if (!etat.est_solde) {
          this.notifications.erreur('La facture ne peut être générée que pour une réservation soldée.');
          return;
        }
        this.factureService.genererFacture(resa, etat);
      },
      error: () => this.notifications.erreur("Impossible de récupérer l'état financier."),
    });
  }
}
