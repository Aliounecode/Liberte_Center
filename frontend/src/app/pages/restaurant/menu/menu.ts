import { Component, signal, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ProduitsService, Produit } from '../../../core/services/produits';

@Component({
  selector: 'app-restaurant-menu',
  standalone: true,
  imports: [DecimalPipe, FormsModule],
  templateUrl: './menu.html',
  styleUrl: './menu.css',
})
export class RestaurantMenu implements OnInit {
  produits = signal<Produit[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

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

  constructor(private produitsService: ProduitsService) {}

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
        this.erreur.set('Impossible de charger le menu.');
        this.chargement.set(false);
      },
    });
  }

  ouvrirCreation() {
    this.modeEdition.set(false);
    this.idEnCours.set(null);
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
      next: () => {
        this.envoi.set(false);
        this.charger();
        this.fermerModale();
      },
      error: (err) => {
        this.envoi.set(false);
        this.erreurModale.set(err?.error?.detail ?? 'Erreur.');
      },
    });
  }

  basculerDispo(p: Produit) {
    this.produitsService.modifier(p.id_produit, { disponible: !p.disponible }).subscribe({
      next: () => this.charger(),
    });
  }

  icone(cat: string): string {
    const t = cat.toLowerCase();
    if (t.includes('boisson')) return '🥤';
    if (t.includes('plat')) return '🍽️';
    if (t.includes('dessert')) return '🍰';
    if (t.includes('snack')) return '🥐';
    return '🍴';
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
        this.fermerReappro();
        this.charger();
      },
      error: (err) => this.erreur.set(err?.error?.detail ?? 'Erreur lors du réapprovisionnement.'),
    });
  }
}
