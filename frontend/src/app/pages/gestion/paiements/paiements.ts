import { Component, computed, signal, inject, OnInit } from '@angular/core';
import { DecimalPipe, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ReservationsService } from '../../../core/services/reservations';
import {
  PaiementsService,
  EtatFinancier,
  PaiementCreation,
  PaiementAVerifier,
  StatutPaiement,
} from '../../../core/services/paiements';
import { Reservation } from '../../../core/models/reservation';
import { FactureService } from '../../../core/services/facture';
import { NotificationsService } from '../../../core/services/notifications';
import { libelleCreneau } from '../../../core/utils/tarification';
import { copierTexte } from '../../../core/utils/presse-papier';
import { libelleStatutPaiement, libelleModePaiement } from '../../../core/utils/statuts';
import { Icone } from '../../../shared/icone/icone';
import { LogoPaiement } from '../../../shared/logo-paiement/logo-paiement';

@Component({
  selector: 'app-gestion-paiements',
  standalone: true,
  imports: [DecimalPipe, DatePipe, FormsModule, Icone, LogoPaiement],
  templateUrl: './paiements.html',
  styleUrl: './paiements.css',
})
export class GestionPaiements implements OnInit {
  libelleCreneau = libelleCreneau;
  libelleStatutPaiement = libelleStatutPaiement;
  libelleMode = libelleModePaiement;
  modes: PaiementCreation['mode_paiement'][] = ['wave', 'orange_money', 'free_money', 'especes', 'virement'];
  private notifications = inject(NotificationsService);
  private paiementsService = inject(PaiementsService);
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
    private factureService: FactureService,
  ) {}

  ngOnInit() {
    this.charger();
  }

  charger() {
    this.chargement.set(true);
    this.chargerAVerifier();
    // Réservations qui reçoivent des paiements : validées (paiement attendu) et confirmées
    this.reservationsService.lister().subscribe({
      next: (toutes) => {
        const data = toutes.filter((r) => r.statut === 'validee' || r.statut === 'confirmee');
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

  // --- Paiements mobiles à vérifier
  filtreVerif = signal<StatutPaiement>('en_verification');
  aVerifier = signal<PaiementAVerifier[]>([]);
  chargementVerif = signal(true);
  nbAVerifier = this.paiementsService.nbAVerifier;
  modaleVerif = signal<{ paiement: PaiementAVerifier; action: 'confirmer' | 'refuser' } | null>(null);
  montantRecu = 0;
  motifRejet = '';
  envoiVerif = signal(false);
  erreurVerif = signal<string | null>(null);
  titreVerif = computed(() => (this.modaleVerif()?.action === 'confirmer' ? "Confirmer la réception" : 'Paiement non reçu'));

  changerFiltreVerif(f: StatutPaiement) {
    this.filtreVerif.set(f);
    this.chargerAVerifier();
  }

  chargerAVerifier() {
    this.chargementVerif.set(true);
    this.paiementsService.aVerifier(this.filtreVerif()).subscribe({
      next: (l) => {
        this.aVerifier.set(l);
        this.chargementVerif.set(false);
      },
      error: () => {
        this.chargementVerif.set(false);
        this.notifications.erreur('Impossible de charger les paiements à vérifier.');
      },
    });
  }

  copier(texte: string, libelle: string) {
    void copierTexte(texte, this.notifications, libelle);
  }

  ouvrirVerif(paiement: PaiementAVerifier, action: 'confirmer' | 'refuser') {
    this.modaleVerif.set({ paiement, action });
    this.montantRecu = paiement.montant;
    this.motifRejet = '';
    this.erreurVerif.set(null);
  }

  fermerVerif() {
    this.modaleVerif.set(null);
  }

  validerVerif() {
    const m = this.modaleVerif();
    if (!m) return;
    const accepte = m.action === 'confirmer';
    if (!accepte && !this.motifRejet.trim()) {
      this.erreurVerif.set('Indiquez pourquoi (ex. transaction introuvable sur le relevé).');
      return;
    }
    if (accepte && this.montantRecu <= 0) {
      this.erreurVerif.set('Le montant reçu doit être positif.');
      return;
    }
    this.envoiVerif.set(true);
    this.paiementsService
      .verifier(m.paiement.id_paiement, {
        accepte,
        montant_recu: accepte && this.montantRecu !== m.paiement.montant ? this.montantRecu : null,
        motif_rejet: accepte ? null : this.motifRejet.trim(),
      })
      .subscribe({
        next: () => {
          this.envoiVerif.set(false);
          this.fermerVerif();
          this.notifications.succes(accepte ? 'Paiement confirmé.' : 'Paiement refusé.');
          this.chargerAVerifier();
          this.paiementsService.rafraichirCompteur();
          this.chargerEtat(m.paiement.id_reservation);
        },
        error: (err) => {
          this.envoiVerif.set(false);
          const d = err?.error?.detail;
          this.erreurVerif.set(typeof d === 'string' ? d : 'Vérification impossible.');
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
    if (etat && !etat.acompte_verse) {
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
          this.paiementsService.rafraichirCompteur();
          this.charger();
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
