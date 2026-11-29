import { Component, signal, inject, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ReservationsService } from '../../../core/services/reservations';
import {
  PaiementsService,
  EtatFinancier,
  PaiementCreation,
} from '../../../core/services/paiements';
import { Reservation } from '../../../core/models/reservation';
import { FactureService } from '../../../core/services/facture';
import { NotificationsService } from '../../../core/services/notifications';
import { Icone } from '../../../shared/icone/icone';

@Component({
  selector: 'app-gestion-paiements',
  standalone: true,
  imports: [DecimalPipe, FormsModule, Icone],
  templateUrl: './paiements.html',
})
export class GestionPaiements implements OnInit {
  private notifications = inject(NotificationsService);
  reservations = signal<Reservation[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  // État financier chargé par réservation (id -> état)
  etats = signal<Record<number, EtatFinancier>>({});

  // Modale de paiement
  modaleOuverte = signal(false);
  resaActive = signal<Reservation | null>(null);
  etatActif = signal<EtatFinancier | null>(null);
  envoi = signal(false);
  erreurModale = signal<string | null>(null);

  // Champs du formulaire de paiement
  montant = 0;
  modePaiement: PaiementCreation['mode_paiement'] = 'wave';
  typePaiement: PaiementCreation['type_paiement'] = 'acompte';
  reference = '';

  constructor(
    private reservationsService: ReservationsService,
    private paiementsService: PaiementsService,
    private factureService: FactureService,
  ) {}

  ngOnInit() {
    this.charger();
  }

  charger() {
    this.chargement.set(true);
    // On charge les réservations validées (celles qui reçoivent des paiements)
    this.reservationsService.lister('validee').subscribe({
      next: (data) => {
        this.reservations.set(data);
        this.chargement.set(false);
        // Charger l'état financier de chacune
        data.forEach((r) => this.chargerEtat(r.id_reservation));
      },
      error: () => {
        this.erreur.set('Impossible de charger les réservations.');
        this.chargement.set(false);
      },
    });
  }

  chargerEtat(idResa: number) {
    this.paiementsService.etatFinancier(idResa).subscribe({
      next: (etat) => {
        this.etats.update((m) => ({ ...m, [idResa]: etat }));
      },
    });
  }
  genererFacture(resa: Reservation) {
    const etat = this.etats()[resa.id_reservation];
    if (!etat) return;
    this.factureService.genererFacture(resa, etat);
  }

  ouvrirModale(resa: Reservation) {
    this.resaActive.set(resa);
    this.etatActif.set(this.etats()[resa.id_reservation] ?? null);
    this.erreurModale.set(null);
    // Pré-remplir intelligemment
    const etat = this.etats()[resa.id_reservation];
    if (resa.type_location === 'demi_journee') {
      this.typePaiement = 'total';
      this.montant = etat?.montant_restant ?? resa.montant_total;
    } else if (etat && !etat.acompte_verse) {
      this.typePaiement = 'acompte';
      this.montant = etat.montant_acompte_attendu;
    } else {
      this.typePaiement = 'solde';
      this.montant = etat?.montant_restant ?? 0;
    }
    this.modePaiement = 'wave';
    this.reference = '';
    this.modaleOuverte.set(true);
  }

  fermerModale() {
    this.modaleOuverte.set(false);
    this.resaActive.set(null);
  }

  enregistrer() {
    const resa = this.resaActive();
    if (!resa) return;
    if (this.montant <= 0) {
      this.erreurModale.set('Le montant doit être positif.');
      return;
    }

    this.envoi.set(true);
    this.erreurModale.set(null);
    this.paiementsService
      .enregistrer({
        id_reservation: resa.id_reservation,
        montant: this.montant,
        mode_paiement: this.modePaiement,
        type_paiement: this.typePaiement,
        reference: this.reference || null,
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.notifications.succes('Paiement enregistré.');
          this.chargerEtat(resa.id_reservation); // recharger l'état
          this.fermerModale();
        },
        error: (err) => {
          this.envoi.set(false);
          this.erreurModale.set(this.extraireErreur(err));
        },
      });
  }

  // Helper : pourcentage payé
  pourcentage(idResa: number): number {
    const e = this.etats()[idResa];
    if (!e || e.montant_total === 0) return 0;
    return Math.min(Math.round((e.montant_paye / e.montant_total) * 100), 100);
  }

  libelleType(type: string): string {
    const map: Record<string, string> = {
      demi_journee: 'Demi-journée',
      journee: 'Journée',
      mois: 'Mensuel',
    };
    return map[type] ?? type;
  }

  nomClient(r: {
    client_nom?: string | null;
    client_compte_nom?: string | null;
    client_telephone?: string | null;
    id_client?: number | null;
  }): string {
    if (r.client_nom) return r.client_nom + ' (passage)';
    if (r.client_compte_nom) return r.client_compte_nom;
    return 'Client #' + r.id_client;
  }
  private extraireErreur(err: any): string {
    const detail = err?.error?.detail;
    if (!detail) return "Erreur lors de l'enregistrement.";
    // Si c'est une chaîne simple
    if (typeof detail === 'string') return detail;
    // Si c'est une liste d'erreurs de validation (422)
    if (Array.isArray(detail)) {
      return detail.map((e: any) => e.msg || 'Champ invalide').join(', ');
    }
    return "Erreur lors de l'enregistrement.";
  }
}
