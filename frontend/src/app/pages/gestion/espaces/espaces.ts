import { Component, signal, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { EspacesService } from '../../../core/services/espaces';
import { Espace } from '../../../core/models/espace';

@Component({
  selector: 'app-gestion-espaces',
  standalone: true,
  imports: [DecimalPipe, FormsModule],
  templateUrl: './espaces.html',
  styleUrl: './espaces.css',
})
export class GestionEspaces implements OnInit {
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
      next: () => {
        this.envoi.set(false);
        this.charger();
        this.fermerModale();
      },
      error: (err) => {
        this.envoi.set(false);
        this.erreurModale.set(err?.error?.detail ?? "Erreur lors de l'enregistrement.");
      },
    });
  }

  basculerDisponibilite(espace: Espace) {
    this.espacesService.modifier(espace.id_espace, { disponible: !espace.disponible }).subscribe({
      next: () => this.charger(),
      error: (err) => this.erreur.set(err?.error?.detail ?? 'Erreur.'),
    });
  }
  supprimer(espace: Espace) {
    const ok = confirm(
      `Supprimer définitivement l'espace « ${espace.nom} » ?\n\n` +
        `Cette action est irréversible. Si l'espace a des réservations, la suppression sera refusée.`,
    );
    if (!ok) return;

    this.espacesService.supprimer(espace.id_espace).subscribe({
      next: () => this.charger(),
      error: (err) => {
        // Afficher le message du backend (ex. "X réservations y sont liées")
        this.erreur.set(err?.error?.detail ?? 'Impossible de supprimer cet espace.');
      },
    });
  }
}
