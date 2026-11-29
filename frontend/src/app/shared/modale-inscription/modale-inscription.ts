import { DatePipe, DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Evenement } from '../../core/models/evenement';
import { EvenementsService } from '../../core/services/evenements';
import { NotificationsService } from '../../core/services/notifications';
import { Icone } from '../icone/icone';

/** Modale de participation : modalités fixées par la direction, puis formulaire d'inscription (sans compte). */
@Component({
  selector: 'app-modale-inscription',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, DatePipe, DecimalPipe, Icone],
  templateUrl: './modale-inscription.html',
  styleUrl: './modale-inscription.css',
})
export class ModaleInscription {
  private service = inject(EvenementsService);
  private notifications = inject(NotificationsService);

  evenement = input.required<Evenement>();
  fermer = output<void>();
  inscrit = output<void>();

  envoi = signal(false);
  erreur = signal<string | null>(null);
  reussi = signal(false);
  f = { nom: '', telephone: '', email: '', nb_places: 1, message: '' };

  valider(): void {
    const e = this.evenement();
    if (this.f.nom.trim().length < 2) return this.erreur.set('Indiquez votre nom.');
    if (this.f.telephone.trim().length < 6) return this.erreur.set('Indiquez un numéro de téléphone valide.');
    if (this.f.nb_places < 1) return this.erreur.set('Choisissez au moins une place.');
    if (e.places_restantes !== null && this.f.nb_places > e.places_restantes)
      return this.erreur.set(`Il ne reste que ${e.places_restantes} place(s).`);
    this.erreur.set(null);
    this.envoi.set(true);
    this.service
      .sInscrire(e.id_evenement, {
        nom: this.f.nom.trim(),
        telephone: this.f.telephone.trim(),
        email: this.f.email.trim() || null,
        nb_places: this.f.nb_places,
        message: this.f.message.trim() || null,
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.reussi.set(true);
          this.notifications.succes('Inscription enregistrée');
          this.inscrit.emit();
        },
        error: (err) => {
          this.envoi.set(false);
          const detail = err?.error?.detail;
          this.erreur.set(typeof detail === 'string' ? detail : "L'inscription a échoué. Réessayez dans un instant.");
        },
      });
  }
}
