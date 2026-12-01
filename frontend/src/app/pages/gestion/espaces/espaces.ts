import { Component, signal, inject, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { EspacesService } from '../../../core/services/espaces';
import { Espace } from '../../../core/models/espace';
import { NotificationsService } from '../../../core/services/notifications';
import { ttc } from '../../../core/utils/tarification';
import { Icone } from '../../../shared/icone/icone';
import { Image } from '../../../shared/image/image';
import { Motif } from '../../../shared/motif/motif';
import { TeleverseurImage } from '../../../shared/televerseur-image/televerseur-image';

@Component({
  selector: 'app-gestion-espaces',
  standalone: true,
  imports: [DecimalPipe, FormsModule, Icone, Image, Motif, TeleverseurImage],
  templateUrl: './espaces.html',
  styleUrl: './espaces.css',
})
export class GestionEspaces implements OnInit {
  ttc = ttc;
  private notifications = inject(NotificationsService);

  // Photo : en édition, envoi immédiat ; en création, envoi après la création de l'espace
  photoActuelle = signal<string | null>(null);
  photoEnAttente = signal<File | null>(null);
  photoApercu = signal<string | null>(null);
  photoEnCours = signal(false);
  espaces = signal<Espace[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  // Modale
  modaleOuverte = signal(false);
  modeEdition = signal(false); // false = création, true = modification
  idEnCours = signal<number | null>(null);
  envoi = signal(false);
  erreurModale = signal<string | null>(null);

  // Champs du formulaire
  f = {
    nom: '',
    type: 'bureau',
    capacite: 1,
    prix_jour: 0,
    prix_demi_journee: null as number | null,
    prix_mois: null as number | null,
    description: '',
    equipements: '',
    disponible: true,
  };

  constructor(private espacesService: EspacesService) {}

  ngOnInit() {
    this.charger();
  }

  charger() {
    this.chargement.set(true);
    this.espacesService.lister().subscribe({
      next: (data) => {
        this.espaces.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger les espaces.');
        this.chargement.set(false);
      },
    });
  }

  ouvrirCreation() {
    this.modeEdition.set(false);
    this.idEnCours.set(null);
    this.f = {
      nom: '',
      type: 'bureau',
      capacite: 1,
      prix_jour: 0,
      prix_demi_journee: null,
      prix_mois: null,
      description: '',
      equipements: '',
      disponible: true,
    };
    this.erreurModale.set(null);
    this.photoActuelle.set(null);
    this.photoEnAttente.set(null);
    this.photoApercu.set(null);
    this.modaleOuverte.set(true);
  }

  ouvrirEdition(espace: Espace) {
    this.modeEdition.set(true);
    this.idEnCours.set(espace.id_espace);
    this.f = {
      nom: espace.nom,
      type: espace.type,
      capacite: espace.capacite,
      prix_jour: espace.prix_jour,
      prix_demi_journee: espace.prix_demi_journee ?? null,
      prix_mois: espace.prix_mois ?? null,
      description: espace.description ?? '',
      equipements: espace.equipements ?? '',
      disponible: espace.disponible,
    };
    this.photoActuelle.set(espace.photo_url ?? null);
    this.photoEnAttente.set(null);
    this.photoApercu.set(null);
    this.erreurModale.set(null);
    this.modaleOuverte.set(true);
  }

  fermerModale() {
    this.modaleOuverte.set(false);
  }

  enregistrer() {
    if (!this.f.nom || this.f.prix_jour <= 0) {
      this.erreurModale.set('Le nom et le prix journalier sont obligatoires.');
      return;
    }
    this.envoi.set(true);
    this.erreurModale.set(null);

    const donnees: Partial<Espace> = { ...this.f };

    const obs = this.modeEdition()
      ? this.espacesService.modifier(this.idEnCours()!, donnees)
      : this.espacesService.creer(donnees);

    obs.subscribe({
      next: (espace) => {
        const fichier = this.photoEnAttente();
        if (!this.modeEdition() && fichier) {
          // Création : on téléverse la photo maintenant que l'id existe
          this.espacesService.televerserPhoto(espace.id_espace, fichier).subscribe({
            next: () => this.terminerEnregistrement(),
            error: () => {
              this.notifications.erreur("Espace créé, mais la photo n'a pas pu être envoyée.");
              this.terminerEnregistrement();
            },
          });
        } else {
          this.terminerEnregistrement();
        }
      },
      error: (err) => {
        this.envoi.set(false);
        this.erreurModale.set(err?.error?.detail ?? "Erreur lors de l'enregistrement.");
      },
    });
  }

  private terminerEnregistrement() {
    this.envoi.set(false);
    this.notifications.succes(this.modeEdition() ? 'Espace mis à jour.' : 'Espace créé.');
    this.charger();
    this.fermerModale();
  }

  choisirPhoto(fichier: File) {
    if (this.modeEdition()) {
      this.photoEnCours.set(true);
      this.espacesService.televerserPhoto(this.idEnCours()!, fichier).subscribe({
        next: (e) => {
          this.photoActuelle.set(e.photo_url ?? null);
          this.photoEnCours.set(false);
          this.notifications.succes('Photo mise à jour.');
          this.charger();
        },
        error: (err) => {
          this.photoEnCours.set(false);
          this.notifications.erreur(err?.error?.detail ?? "Impossible d'envoyer la photo.");
        },
      });
    } else {
      this.photoEnAttente.set(fichier);
      const ancien = this.photoApercu();
      if (ancien) URL.revokeObjectURL(ancien);
      this.photoApercu.set(URL.createObjectURL(fichier));
    }
  }

  retirerPhoto() {
    if (!this.modeEdition()) {
      this.photoEnAttente.set(null);
      this.photoApercu.set(null);
      return;
    }
    this.photoEnCours.set(true);
    this.espacesService.retirerPhoto(this.idEnCours()!).subscribe({
      next: () => {
        this.photoActuelle.set(null);
        this.photoEnCours.set(false);
        this.notifications.info('Photo retirée.');
        this.charger();
      },
      error: (err) => {
        this.photoEnCours.set(false);
        this.notifications.erreur(err?.error?.detail ?? 'Impossible de retirer la photo.');
      },
    });
  }

  basculerDisponibilite(espace: Espace) {
    this.espacesService.modifier(espace.id_espace, { disponible: !espace.disponible }).subscribe({
      next: () => {
        this.notifications.succes(espace.disponible ? 'Espace désactivé.' : 'Espace activé.');
        this.charger();
      },
      error: (err) => this.notifications.erreur(err?.error?.detail ?? 'Erreur.'),
    });
  }

  async supprimer(espace: Espace) {
    const ok = await this.notifications.confirmer({
      titre: `Supprimer « ${espace.nom} » ?`,
      message:
        "Cette action est irréversible. Si l'espace a des réservations, la suppression sera refusée.",
      confirmer: 'Supprimer',
      danger: true,
    });
    if (!ok) return;
    this.espacesService.supprimer(espace.id_espace).subscribe({
      next: () => {
        this.notifications.succes('Espace supprimé.');
        this.charger();
      },
      error: (err) =>
        this.notifications.erreur(err?.error?.detail ?? 'Impossible de supprimer cet espace.'),
    });
  }
}
