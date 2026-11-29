import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DemandeEvenement, TYPES_EVENEMENT, TypeEvenement, libelleTypeEvenement } from '../../../core/models/evenement';
import { DemandesEvenementsService } from '../../../core/services/demandes-evenements';
import { NotificationsService } from '../../../core/services/notifications';
import { EvenementsPublics } from '../../../shared/evenements-publics/evenements-publics';
import { Icone } from '../../../shared/icone/icone';

@Component({
  selector: 'app-evenements-client',
  standalone: true,
  imports: [FormsModule, DatePipe, DecimalPipe, EvenementsPublics, Icone],
  templateUrl: './evenements.html',
  styleUrl: './evenements.css',
})
export class EvenementsClient implements OnInit {
  private service = inject(DemandesEvenementsService);
  private notifications = inject(NotificationsService);

  readonly types = TYPES_EVENEMENT;
  readonly libelleType = libelleTypeEvenement;
  readonly aujourdhui = new Date().toISOString().slice(0, 10);

  onglet = signal<'programme' | 'demande'>('programme');
  demandes = signal<DemandeEvenement[]>([]);
  chargement = signal(true);
  envoi = signal(false);
  erreur = signal<string | null>(null);

  f = this.formulaireVide();

  private formulaireVide() {
    return {
      titre: '',
      type: 'atelier_creatif' as TypeEvenement,
      description: '',
      date_souhaitee: '',
      date_alternative: '',
      heure_debut: '',
      heure_fin: '',
      nb_invites: 20,
      budget: null as number | null,
      besoins: '',
      telephone: '',
    };
  }

  ngOnInit(): void {
    this.charger();
  }

  charger(): void {
    this.service.mesDemandes().subscribe({
      next: (d) => {
        this.demandes.set(d);
        this.chargement.set(false);
      },
      error: () => this.chargement.set(false),
    });
  }

  tonStatut(statut: string): string {
    return ({ en_attente: 'attente', acceptee: 'succes', refusee: 'danger', annulee: '' } as Record<string, string>)[statut] ?? '';
  }

  libelleStatut(statut: string): string {
    return (
      ({ en_attente: 'En attente', acceptee: 'Acceptée', refusee: 'Refusée', annulee: 'Annulée' } as Record<string, string>)[statut] ?? statut
    );
  }

  envoyer(): void {
    const f = this.f;
    if (f.titre.trim().length < 3) return this.erreur.set("Donnez un titre à votre événement.");
    if (f.description.trim().length < 10) return this.erreur.set('Décrivez votre projet en quelques phrases.');
    if (!f.date_souhaitee) return this.erreur.set('Choisissez la date souhaitée.');
    if (f.date_souhaitee < this.aujourdhui) return this.erreur.set('La date souhaitée ne peut pas être passée.');
    if (f.heure_debut && f.heure_fin && f.heure_fin <= f.heure_debut)
      return this.erreur.set("L'heure de fin doit être après l'heure de début.");
    if (!f.nb_invites || f.nb_invites < 1) return this.erreur.set("Indiquez le nombre d'invités.");
    if (f.telephone.trim().length < 6) return this.erreur.set('Indiquez un numéro pour vous joindre.');

    this.erreur.set(null);
    this.envoi.set(true);
    this.service
      .creer({
        titre: f.titre.trim(),
        type: f.type,
        description: f.description.trim(),
        date_souhaitee: f.date_souhaitee,
        date_alternative: f.date_alternative || null,
        heure_debut: f.heure_debut || null,
        heure_fin: f.heure_fin || null,
        nb_invites: f.nb_invites,
        budget: f.budget || null,
        besoins: f.besoins.trim() || null,
        telephone: f.telephone.trim(),
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.notifications.succes('Demande envoyée à la direction');
          this.f = this.formulaireVide();
          this.charger();
        },
        error: (err) => {
          this.envoi.set(false);
          const detail = err?.error?.detail;
          this.erreur.set(
            typeof detail === 'string' ? detail : Array.isArray(detail) ? (detail[0]?.msg ?? 'Formulaire invalide') : "L'envoi a échoué. Réessayez.",
          );
        },
      });
  }

  async annuler(d: DemandeEvenement): Promise<void> {
    const ok = await this.notifications.confirmer({
      titre: 'Annuler cette demande ?',
      message: `« ${d.titre} » ne sera plus étudiée par la direction.`,
      confirmer: 'Annuler la demande',
      annuler: 'Garder',
      danger: true,
    });
    if (!ok) return;
    this.service.annuler(d.id_demande).subscribe({
      next: () => {
        this.notifications.succes('Demande annulée');
        this.charger();
      },
      error: (err) => this.notifications.erreur(err?.error?.detail ?? "L'annulation a échoué"),
    });
  }
}
