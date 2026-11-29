import { Component, computed, inject, OnInit, signal } from '@angular/core';
import { DatePipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { EvenementsService } from '../../../core/services/evenements';
import { EspacesService } from '../../../core/services/espaces';
import { Evenement, Inscription, StatutEvenement, TYPES_EVENEMENT, libelleTypeEvenement } from '../../../core/models/evenement';
import { Espace } from '../../../core/models/espace';
import { NotificationsService } from '../../../core/services/notifications';
import { Icone } from '../../../shared/icone/icone';
import { Image } from '../../../shared/image/image';
import { Motif } from '../../../shared/motif/motif';
import { TeleverseurImage } from '../../../shared/televerseur-image/televerseur-image';

/** "2026-12-01T10:00:00" -> "2026-12-01T10:00" (valeur d'un input datetime-local). */
const versChamp = (iso: string): string => iso.slice(0, 16);
/** Valeur datetime-local -> ISO naïf attendu par le backend (heure locale, sans fuseau). */
const versIso = (champ: string): string => (champ.length === 16 ? `${champ}:00` : champ);

const LIBELLES_STATUT: Record<StatutEvenement, string> = {
  a_venir: 'À venir',
  en_cours: 'En cours',
  terminee: 'Terminé',
};

@Component({
  selector: 'app-gestion-evenements',
  standalone: true,
  imports: [DatePipe, DecimalPipe, FormsModule, Icone, Image, Motif, TeleverseurImage],
  templateUrl: './evenements.html',
  styleUrl: './evenements.css',
})
export class GestionEvenements implements OnInit {
  private notifications = inject(NotificationsService);
  private service = inject(EvenementsService);
  private espacesService = inject(EspacesService);

  readonly types = TYPES_EVENEMENT;
  readonly libelleType = libelleTypeEvenement;
  readonly libelleStatut = (s: StatutEvenement) => LIBELLES_STATUT[s];

  evenements = signal<Evenement[]>([]);
  espaces = signal<Espace[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);
  filtre = signal<'tous' | StatutEvenement | 'brouillon'>('tous');

  affiches = computed(() => {
    const f = this.filtre();
    const tous = this.evenements();
    if (f === 'tous') return tous;
    if (f === 'brouillon') return tous.filter((e) => !e.publie);
    return tous.filter((e) => e.statut === f);
  });

  // Modale d'édition
  modaleOuverte = signal(false);
  modeEdition = signal(false);
  idEnCours = signal<number | null>(null);
  envoi = signal(false);
  erreurModale = signal<string | null>(null);
  photoActuelle = signal<string | null>(null);
  photoEnAttente = signal<File | null>(null);
  photoApercu = signal<string | null>(null);
  photoEnCours = signal(false);

  f = this.formulaireVide();

  // Modale des inscrits
  inscritsDe = signal<Evenement | null>(null);
  inscrits = signal<Inscription[]>([]);
  chargementInscrits = signal(false);
  totalPlaces = computed(() => this.inscrits().reduce((t, i) => t + i.nb_places, 0));

  ngOnInit() {
    this.charger();
    this.espacesService.lister().subscribe({ next: (e) => this.espaces.set(e) });
  }

  private formulaireVide() {
    return {
      titre: '',
      type: 'atelier_creatif' as string,
      description: '',
      date_debut: '',
      date_fin: '',
      lieu: '',
      id_espace: null as number | null,
      prix: 0,
      places_max: null as number | null,
      modalites: '',
      inscription_ouverte: true,
      publie: true,
    };
  }

  charger() {
    this.chargement.set(true);
    this.service.listerGestion().subscribe({
      next: (data) => {
        this.evenements.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger les événements.');
        this.chargement.set(false);
      },
    });
  }

  ton(e: Evenement): string | null {
    return e.statut === 'en_cours' ? 'succes' : e.statut === 'a_venir' ? 'info' : null;
  }

  compter(statut: StatutEvenement | 'brouillon'): number {
    return statut === 'brouillon'
      ? this.evenements().filter((e) => !e.publie).length
      : this.evenements().filter((e) => e.statut === statut).length;
  }

  // ---------- Création / édition
  ouvrirCreation() {
    this.modeEdition.set(false);
    this.idEnCours.set(null);
    this.f = this.formulaireVide();
    this.photoActuelle.set(null);
    this.photoEnAttente.set(null);
    this.photoApercu.set(null);
    this.erreurModale.set(null);
    this.modaleOuverte.set(true);
  }

  ouvrirEdition(e: Evenement) {
    this.modeEdition.set(true);
    this.idEnCours.set(e.id_evenement);
    this.f = {
      titre: e.titre,
      type: e.type,
      description: e.description ?? '',
      date_debut: versChamp(e.date_debut),
      date_fin: versChamp(e.date_fin),
      lieu: e.lieu ?? '',
      id_espace: e.id_espace,
      prix: e.prix,
      places_max: e.places_max,
      modalites: e.modalites ?? '',
      inscription_ouverte: e.inscription_ouverte,
      publie: e.publie,
    };
    this.photoActuelle.set(e.photo_url);
    this.photoEnAttente.set(null);
    this.photoApercu.set(null);
    this.erreurModale.set(null);
    this.modaleOuverte.set(true);
  }

  fermerModale() {
    this.modaleOuverte.set(false);
  }

  /** Choisir un espace renseigne automatiquement le lieu s'il est vide. */
  surChoixEspace() {
    const espace = this.espaces().find((x) => x.id_espace === this.f.id_espace);
    if (espace && !this.f.lieu) this.f.lieu = espace.nom;
  }

  enregistrer() {
    if (this.f.titre.trim().length < 3) {
      this.erreurModale.set('Le titre doit contenir au moins 3 caractères.');
      return;
    }
    if (!this.f.date_debut || !this.f.date_fin) {
      this.erreurModale.set('Indiquez la date et l\'heure de début et de fin.');
      return;
    }
    if (this.f.date_fin < this.f.date_debut) {
      this.erreurModale.set('La fin doit être après le début.');
      return;
    }
    this.envoi.set(true);
    this.erreurModale.set(null);

    const donnees = {
      titre: this.f.titre.trim(),
      type: this.f.type,
      description: this.f.description.trim() || null,
      date_debut: versIso(this.f.date_debut),
      date_fin: versIso(this.f.date_fin),
      lieu: this.f.lieu.trim() || null,
      id_espace: this.f.id_espace,
      prix: this.f.prix || 0,
      places_max: this.f.places_max || null,
      modalites: this.f.modalites.trim() || null,
      inscription_ouverte: this.f.inscription_ouverte,
      publie: this.f.publie,
    } as Partial<Evenement>;

    const requete = this.modeEdition()
      ? this.service.modifier(this.idEnCours()!, donnees)
      : this.service.creer(donnees);

    requete.subscribe({
      next: (evenement) => {
        const fichier = this.photoEnAttente();
        if (!this.modeEdition() && fichier) {
          this.service.televerserPhoto(evenement.id_evenement, fichier).subscribe({
            next: () => this.terminer(),
            error: () => {
              this.notifications.erreur("Événement créé, mais la photo n'a pas pu être envoyée.");
              this.terminer();
            },
          });
        } else {
          this.terminer();
        }
      },
      error: (err) => {
        this.envoi.set(false);
        this.erreurModale.set(this.messageErreur(err, "Erreur lors de l'enregistrement."));
      },
    });
  }

  private messageErreur(err: any, defaut: string): string {
    const detail = err?.error?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg).replace('Value error, ', '');
    return defaut;
  }

  private terminer() {
    this.envoi.set(false);
    this.notifications.succes(this.modeEdition() ? 'Événement mis à jour.' : 'Événement créé.');
    this.charger();
    this.fermerModale();
  }

  choisirPhoto(fichier: File) {
    if (this.modeEdition()) {
      this.photoEnCours.set(true);
      this.service.televerserPhoto(this.idEnCours()!, fichier).subscribe({
        next: (e) => {
          this.photoActuelle.set(e.photo_url);
          this.photoEnCours.set(false);
          this.notifications.succes('Photo mise à jour.');
          this.charger();
        },
        error: (err) => {
          this.photoEnCours.set(false);
          this.notifications.erreur(this.messageErreur(err, "Impossible d'envoyer la photo."));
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
    this.service.retirerPhoto(this.idEnCours()!).subscribe({
      next: () => {
        this.photoActuelle.set(null);
        this.photoEnCours.set(false);
        this.notifications.info('Photo retirée.');
        this.charger();
      },
      error: (err) => {
        this.photoEnCours.set(false);
        this.notifications.erreur(this.messageErreur(err, 'Impossible de retirer la photo.'));
      },
    });
  }

  basculerPublication(e: Evenement) {
    this.service.modifier(e.id_evenement, { publie: !e.publie }).subscribe({
      next: () => {
        this.notifications.succes(e.publie ? 'Événement masqué du site.' : 'Événement publié sur le site.');
        this.charger();
      },
      error: (err) => this.notifications.erreur(this.messageErreur(err, 'Erreur.')),
    });
  }

  async supprimer(e: Evenement) {
    const ok = await this.notifications.confirmer({
      titre: `Supprimer « ${e.titre} » ?`,
      message: 'Les inscriptions associées seront supprimées. Cette action est irréversible.',
      confirmer: 'Supprimer',
      danger: true,
    });
    if (!ok) return;
    this.service.supprimer(e.id_evenement).subscribe({
      next: () => {
        this.notifications.succes('Événement supprimé.');
        this.charger();
      },
      error: (err) => this.notifications.erreur(this.messageErreur(err, 'Impossible de supprimer.')),
    });
  }

  // ---------- Inscrits
  voirInscrits(e: Evenement) {
    this.inscritsDe.set(e);
    this.inscrits.set([]);
    this.chargementInscrits.set(true);
    this.service.listerInscriptions(e.id_evenement).subscribe({
      next: (liste) => {
        this.inscrits.set(liste);
        this.chargementInscrits.set(false);
      },
      error: () => {
        this.chargementInscrits.set(false);
        this.notifications.erreur('Impossible de charger les inscrits.');
      },
    });
  }

  fermerInscrits() {
    this.inscritsDe.set(null);
  }

  async retirerInscription(i: Inscription) {
    const e = this.inscritsDe();
    if (!e) return;
    const ok = await this.notifications.confirmer({
      titre: `Retirer l'inscription de ${i.nom} ?`,
      message: `${i.nb_places} place(s) seront libérées.`,
      confirmer: 'Retirer',
      danger: true,
    });
    if (!ok) return;
    this.service.supprimerInscription(e.id_evenement, i.id_inscription).subscribe({
      next: () => {
        this.inscrits.update((l) => l.filter((x) => x.id_inscription !== i.id_inscription));
        this.notifications.succes('Inscription retirée.');
        this.charger();
      },
      error: (err) => this.notifications.erreur(this.messageErreur(err, 'Impossible de retirer.')),
    });
  }
}
