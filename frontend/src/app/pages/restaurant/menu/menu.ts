import { Component, signal, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ProduitsService, Produit } from '../../../core/services/produits';
import { NotificationsService } from '../../../core/services/notifications';
import { Icone } from '../../../shared/icone/icone';
import { Image } from '../../../shared/image/image';
import { Motif } from '../../../shared/motif/motif';
import { TeleverseurImage } from '../../../shared/televerseur-image/televerseur-image';

@Component({
  selector: 'app-restaurant-menu',
  standalone: true,
  imports: [DecimalPipe, FormsModule, Icone, Image, Motif, TeleverseurImage],
  templateUrl: './menu.html',
})
export class RestaurantMenu implements OnInit {
  produits = signal<Produit[]>([]);
  chargement = signal(true);
  photoEnCours = signal(false);
  fichierEnAttente: File | null = null;
  produitEdite = signal<Produit | null>(null);

  modaleOuverte = signal(false);
  modeEdition = signal(false);
  idEnCours = signal<number | null>(null);
  envoi = signal(false);
  erreurModale = signal<string | null>(null);

  f = {
    nom: '',
    description: '',
    prix: 0,
    categorie: 'boisson',
    disponible: true,
    stock_actuel: 0,
    seuil_alerte: 5,
  };
  // Réapprovisionnement
  modaleReappro = signal(false);
  produitReappro = signal<Produit | null>(null);
  quantiteReappro = 0;

  constructor(
    private produitsService: ProduitsService,
    private notifications: NotificationsService,
  ) {}

  ngOnInit() {
    this.charger();
  }

  charger() {
    this.chargement.set(true);
    this.produitsService.lister().subscribe({
      next: (data) => {
        this.produits.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.notifications.erreur('Impossible de charger le menu.');
        this.chargement.set(false);
      },
    });
  }

  ouvrirCreation() {
    this.modeEdition.set(false);
    this.idEnCours.set(null);
    this.produitEdite.set(null);
    this.fichierEnAttente = null;
    this.f = {
      nom: '',
      description: '',
      prix: 0,
      categorie: 'boisson',
      disponible: true,
      stock_actuel: 0,
      seuil_alerte: 5,
    };
    this.erreurModale.set(null);
    this.modaleOuverte.set(true);
  }

  ouvrirEdition(p: Produit) {
    this.modeEdition.set(true);
    this.idEnCours.set(p.id_produit);
    this.produitEdite.set(p);
    this.fichierEnAttente = null;
    this.f = {
      nom: p.nom,
      description: p.description ?? '',
      prix: p.prix,
      categorie: p.categorie,
      disponible: p.disponible,
      stock_actuel: p.stock_actuel,
      seuil_alerte: p.seuil_alerte,
    };
    this.erreurModale.set(null);
    this.modaleOuverte.set(true);
  }

  fermerModale() {
    this.modaleOuverte.set(false);
  }

  enregistrer() {
    if (!this.f.nom || this.f.prix < 0) {
      this.erreurModale.set('Nom et prix obligatoires.');
      return;
    }
    this.envoi.set(true);
    this.erreurModale.set(null);
    const obs = this.modeEdition()
      ? this.produitsService.modifier(this.idEnCours()!, { ...this.f })
      : this.produitsService.creer({ ...this.f });
    obs.subscribe({
      next: (produit) => {
        const fichier = this.fichierEnAttente;
        const terminer = () => {
          this.envoi.set(false);
          this.notifications.succes(this.modeEdition() ? 'Produit enregistré' : 'Produit créé');
          this.charger();
          this.fermerModale();
        };
        if (!fichier) return terminer();
        this.produitsService.televerserPhoto(produit.id_produit, fichier).subscribe({
          next: terminer,
          error: (err) => {
            this.notifications.erreur(err?.error?.detail ?? "Produit enregistré, mais la photo n'a pas pu être envoyée.");
            terminer();
          },
        });
      },
      error: (err) => {
        this.envoi.set(false);
        this.erreurModale.set(err?.error?.detail ?? 'Le produit n\'a pas pu être enregistré.');
      },
    });
  }

  choisirPhoto(fichier: File) {
    const p = this.produitEdite();
    if (!p) {
      this.fichierEnAttente = fichier; // création : envoi après enregistrement
      return;
    }
    this.photoEnCours.set(true);
    this.produitsService.televerserPhoto(p.id_produit, fichier).subscribe({
      next: (maj) => {
        this.photoEnCours.set(false);
        this.produitEdite.set(maj);
        this.notifications.succes('Photo mise à jour');
        this.charger();
      },
      error: (err) => {
        this.photoEnCours.set(false);
        this.notifications.erreur(err?.error?.detail ?? "La photo n'a pas pu être envoyée.");
      },
    });
  }

  retirerPhoto() {
    const p = this.produitEdite();
    this.fichierEnAttente = null;
    if (!p) return;
    this.photoEnCours.set(true);
    this.produitsService.retirerPhoto(p.id_produit).subscribe({
      next: (maj) => {
        this.photoEnCours.set(false);
        this.produitEdite.set(maj);
        this.charger();
      },
      error: (err) => {
        this.photoEnCours.set(false);
        this.notifications.erreur(err?.error?.detail ?? 'Impossible de retirer la photo.');
      },
    });
  }

  basculerDispo(p: Produit) {
    this.produitsService.modifier(p.id_produit, { disponible: !p.disponible }).subscribe({
      next: () => {
        this.notifications.succes(p.disponible ? `${p.nom} masqué` : `${p.nom} affiché`);
        this.charger();
      },
      error: (err) => this.notifications.erreur(err?.error?.detail ?? 'Modification impossible.'),
    });
  }

  ouvrirReappro(p: Produit) {
    this.produitReappro.set(p);
    this.quantiteReappro = 0;
    this.modaleReappro.set(true);
  }
  fermerReappro() {
    this.modaleReappro.set(false);
  }

  confirmerReappro() {
    const p = this.produitReappro();
    if (!p || this.quantiteReappro <= 0) return;
    this.produitsService.reapprovisionner(p.id_produit, this.quantiteReappro).subscribe({
      next: () => {
        this.notifications.succes(`${this.quantiteReappro} × ${p.nom} ajouté au stock`);
        this.fermerReappro();
        this.charger();
      },
      error: (err) =>
        this.notifications.erreur(err?.error?.detail ?? 'Réapprovisionnement impossible.'),
    });
  }
}
