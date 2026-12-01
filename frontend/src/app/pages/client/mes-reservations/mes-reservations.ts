import { Component, computed, inject, signal, OnInit } from '@angular/core';
import { DecimalPipe, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ReservationsService } from '../../../core/services/reservations';
import { AuthService } from '../../../core/services/auth';
import {
  EtatFinancier,
  ModeMobile,
  MoyenPaiement,
  PaiementsService,
  TypePaiement,
} from '../../../core/services/paiements';
import { Reservation } from '../../../core/models/reservation';
import { NotificationsService } from '../../../core/services/notifications';
import { libelleCreneau } from '../../../core/utils/tarification';
import { libelleStatutPaiement, libelleStatutReservation } from '../../../core/utils/statuts';
import { copierTexte } from '../../../core/utils/presse-papier';
import { Icone } from '../../../shared/icone/icone';
import { LogoPaiement } from '../../../shared/logo-paiement/logo-paiement';

type ChoixMontant = 'acompte' | 'solde';

@Component({
  selector: 'app-mes-reservations',
  standalone: true,
  imports: [DecimalPipe, DatePipe, FormsModule, RouterLink, Icone, LogoPaiement],
  templateUrl: './mes-reservations.html',
  styleUrl: './mes-reservations.css',
})
export class MesReservations implements OnInit {
  private reservationsService = inject(ReservationsService);
  private paiementsService = inject(PaiementsService);
  private notifications = inject(NotificationsService);
  private auth = inject(AuthService);

  libelleCreneau = libelleCreneau;
  libelleStatutPaiement = libelleStatutPaiement;
  reservations = signal<Reservation[]>([]);
  etats = signal<Record<number, EtatFinancier>>({});
  chargement = signal(true);
  erreur = signal<string | null>(null);
  annulationEnCours = signal<number | null>(null);

  // Modale de paiement
  moyens = signal<MoyenPaiement[]>([]);
  resaPaiement = signal<Reservation | null>(null);
  mode = signal<ModeMobile>('wave');
  choixMontant = signal<ChoixMontant>('acompte');
  reference = '';
  telephonePayeur = '';
  envoi = signal(false);
  erreurModale = signal<string | null>(null);

  etatPaiement = computed(() => {
    const r = this.resaPaiement();
    return r ? (this.etats()[r.id_reservation] ?? null) : null;
  });

  /** Ce qui reste à payer une fois déduits les paiements déjà déclarés (en vérification). */
  restantAPayer = computed(() => {
    const e = this.etatPaiement();
    return e ? Math.max(Math.round(e.montant_restant - e.montant_en_verification), 0) : 0;
  });

  /** Part d'acompte (60 % TTC) encore à régler. */
  acompteAPayer = computed(() => {
    const e = this.etatPaiement();
    if (!e) return 0;
    const deja = e.montant_paye + e.montant_en_verification;
    return Math.min(Math.max(Math.round(e.montant_acompte_attendu - deja), 0), this.restantAPayer());
  });

  montantChoisi = computed(() => (this.choixMontant() === 'acompte' ? this.acompteAPayer() : this.restantAPayer()));
  moyenActif = computed(() => this.moyens().find((m) => m.mode_paiement === this.mode()) ?? null);

  ngOnInit() {
    this.charger();
    this.paiementsService.moyens().subscribe({ next: (m) => this.moyens.set(m) });
  }

  charger() {
    this.chargement.set(true);
    this.reservationsService.lister().subscribe({
      next: (data) => {
        this.reservations.set(data);
        this.chargement.set(false);
        data.filter((r) => this.paiementPossible(r)).forEach((r) => this.chargerEtat(r.id_reservation));
      },
      error: () => {
        this.erreur.set('Impossible de charger vos réservations.');
        this.chargement.set(false);
      },
    });
  }

  chargerEtat(id: number) {
    this.paiementsService.etatFinancier(id).subscribe({
      next: (etat) => this.etats.update((m) => ({ ...m, [id]: etat })),
    });
  }

  paiementPossible(r: Reservation): boolean {
    return r.statut === 'validee' || r.statut === 'confirmee';
  }

  /** Peut-on encore payer quelque chose ? */
  peutPayer(r: Reservation): boolean {
    const e = this.etats()[r.id_reservation];
    return !!e && this.paiementPossible(r) && e.montant_restant - e.montant_en_verification > 0.5;
  }

  /** Étape courante de la frise : 0 demande, 1 validée, 2 paiement vérifié, 3 confirmée. */
  etape(r: Reservation): number {
    if (r.statut === 'en_attente') return 0;
    if (r.statut === 'validee') return 1;
    return 3;
  }

  etapes = ['Demande envoyée', 'Validée', 'Paiement vérifié', 'Confirmée'];

  enVerification(r: Reservation): boolean {
    return (this.etats()[r.id_reservation]?.montant_en_verification ?? 0) > 0;
  }

  paiementRefuse(r: Reservation) {
    const paiements = this.etats()[r.id_reservation]?.paiements ?? [];
    const dernier = paiements[paiements.length - 1];
    return dernier?.statut === 'rejete' ? dernier : null;
  }

  // --- Modale de paiement
  ouvrirPaiement(r: Reservation) {
    this.resaPaiement.set(r);
    this.erreurModale.set(null);
    this.reference = '';
    this.telephonePayeur = this.auth.utilisateur()?.telephone ?? '';
    this.mode.set('wave');
    this.choixMontant.set(this.acompteAPayer() > 0 ? 'acompte' : 'solde');
  }

  fermerPaiement() {
    this.resaPaiement.set(null);
  }

  copier(texte: string, libelle: string) {
    void copierTexte(texte, this.notifications, libelle);
  }

  declarer() {
    const r = this.resaPaiement();
    const e = this.etatPaiement();
    if (!r || !e) return;
    const montant = this.montantChoisi();
    if (montant <= 0) {
      this.erreurModale.set('Aucun montant à payer pour ce choix.');
      return;
    }
    if (this.reference.trim().length < 6) {
      this.erreurModale.set("Saisissez l'identifiant de transaction reçu par SMS (6 caractères minimum).");
      return;
    }
    if (this.telephonePayeur.trim().length < 6) {
      this.erreurModale.set('Saisissez le numéro avec lequel vous avez payé.');
      return;
    }
    const dejaPaye = e.montant_paye + e.montant_en_verification > 0;
    const type: TypePaiement = this.choixMontant() === 'acompte' ? 'acompte' : dejaPaye ? 'solde' : 'total';

    this.envoi.set(true);
    this.erreurModale.set(null);
    this.paiementsService
      .declarer({
        id_reservation: r.id_reservation,
        montant,
        mode_paiement: this.mode(),
        type_paiement: type,
        reference: this.reference.trim(),
        telephone_payeur: this.telephonePayeur.trim(),
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.notifications.succes('Paiement déclaré. Le gestionnaire va le vérifier.');
          this.chargerEtat(r.id_reservation);
          this.fermerPaiement();
        },
        error: (err) => {
          this.envoi.set(false);
          const detail = err?.error?.detail;
          this.erreurModale.set(typeof detail === 'string' ? detail : 'Impossible de déclarer ce paiement.');
        },
      });
  }

  async annuler(id: number) {
    const confirme = await this.notifications.confirmer({
      titre: 'Annuler cette réservation ?',
      message: 'Cette action est définitive. Vous pourrez toujours réserver à nouveau.',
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

  libelleStatut(statut: string): string {
    return libelleStatutReservation(statut);
  }

  libelleType(type: string): string {
    const map: Record<string, string> = { demi_journee: 'Demi-journée', journee: 'Journée', mois: 'Mensuel' };
    return map[type] ?? type;
  }
}
