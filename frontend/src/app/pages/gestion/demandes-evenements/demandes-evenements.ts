import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { DatePipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { DemandesEvenementsService } from '../../../core/services/demandes-evenements';
import { DemandeEvenement, DisponibiliteDemande, StatutDemande, libelleTypeEvenement } from '../../../core/models/evenement';
import { NotificationsService } from '../../../core/services/notifications';
import { Icone } from '../../../shared/icone/icone';

type Filtre = 'en_attente' | 'acceptee' | 'refusee' | 'toutes';

const LIBELLES: Record<StatutDemande, string> = {
  en_attente: 'En attente',
  acceptee: 'Acceptée',
  refusee: 'Refusée',
  annulee: 'Annulée par le client',
};

@Component({
  selector: 'app-gestion-demandes-evenements',
  standalone: true,
  imports: [DatePipe, DecimalPipe, FormsModule, Icone],
  templateUrl: './demandes-evenements.html',
  styleUrl: './demandes-evenements.css',
})
export class GestionDemandesEvenements implements OnInit {
  private service = inject(DemandesEvenementsService);
  private notifications = inject(NotificationsService);

  readonly libelleType = libelleTypeEvenement;
  readonly libelleStatut = (s: StatutDemande) => LIBELLES[s];

  demandes = signal<DemandeEvenement[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);
  filtre = signal<Filtre>('en_attente');

  affichees = computed(() => {
    const f = this.filtre();
    return f === 'toutes' ? this.demandes() : this.demandes().filter((d) => d.statut === f);
  });
  nbEnAttente = computed(() => this.demandes().filter((d) => d.statut === 'en_attente').length);

  // Détail
  selection = signal<DemandeEvenement | null>(null);
  dispo = signal<DisponibiliteDemande | null>(null);
  chargementDispo = signal(false);
  mode = signal<'detail' | 'accepter' | 'refuser'>('detail');
  envoi = signal(false);
  erreurModale = signal<string | null>(null);
  reponse = '';
  montant: number | null = null;
  idEspace: number | null = null;

  ngOnInit() {
    this.charger();
  }

  charger() {
    this.chargement.set(true);
    this.service.lister().subscribe({
      next: (d) => {
        this.demandes.set(d);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger les demandes.');
        this.chargement.set(false);
      },
    });
  }

  ton(s: StatutDemande): string | null {
    return s === 'acceptee' ? 'succes' : s === 'refusee' ? 'danger' : s === 'en_attente' ? 'attente' : null;
  }

  ouvrir(d: DemandeEvenement) {
    this.selection.set(d);
    this.mode.set('detail');
    this.erreurModale.set(null);
    this.reponse = d.reponse_direction ?? '';
    this.montant = d.montant_propose ?? d.budget;
    this.idEspace = d.id_espace;
    this.dispo.set(null);
    this.chargementDispo.set(true);
    this.service.disponibilite(d.id_demande).subscribe({
      next: (x) => {
        this.dispo.set(x);
        this.chargementDispo.set(false);
        if (d.statut === 'en_attente' && this.idEspace === null) {
          const conseille = x.espaces.find((e) => e.libre && e.assez_grand);
          this.idEspace = conseille?.id_espace ?? null;
        }
      },
      error: () => this.chargementDispo.set(false),
    });
  }

  fermer() {
    this.selection.set(null);
  }

  nomEspace(id: number | null): string | null {
    return this.dispo()?.espaces.find((e) => e.id_espace === id)?.nom ?? null;
  }

  valider() {
    const d = this.selection();
    if (!d) return;
    const refus = this.mode() === 'refuser';
    if (refus && !this.reponse.trim()) {
      this.erreurModale.set('Indiquez le motif du refus : le client le verra.');
      return;
    }
    this.envoi.set(true);
    this.erreurModale.set(null);
    this.service
      .traiter(d.id_demande, {
        statut: refus ? 'refusee' : 'acceptee',
        reponse_direction: this.reponse.trim() || null,
        montant_propose: refus ? null : this.montant || null,
        id_espace: refus ? null : this.idEspace,
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.notifications.succes(refus ? 'Demande refusée.' : 'Demande acceptée.');
          this.fermer();
          this.charger();
        },
        error: (err) => {
          this.envoi.set(false);
          const detail = err?.error?.detail;
          this.erreurModale.set(
            typeof detail === 'string' ? detail : Array.isArray(detail) ? String(detail[0]?.msg).replace('Value error, ', '') : 'Erreur lors du traitement.',
          );
        },
      });
  }
}
