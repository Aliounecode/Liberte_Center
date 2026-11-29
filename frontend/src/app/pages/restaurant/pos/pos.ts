import { Component, signal, computed, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { ProduitsService, Produit } from '../../../core/services/produits';
import { CommandesService } from '../../../core/services/commandes';
import { NotificationsService } from '../../../core/services/notifications';
import { Icone } from '../../../shared/icone/icone';
import { Image } from '../../../shared/image/image';
import { Motif } from '../../../shared/motif/motif';

interface LignePanier {
  produit: Produit;
  quantite: number;
}

@Component({
  selector: 'app-pos',
  standalone: true,
  imports: [DecimalPipe, Icone, Image, Motif],
  templateUrl: './pos.html',
  styleUrl: './pos.css',
})
export class Pos implements OnInit {
  produits = signal<Produit[]>([]);
  categories = signal<string[]>([]);
  categorieActive = signal<string>('toutes');
  chargement = signal(true);

  panier = signal<LignePanier[]>([]);
  envoi = signal(false);
  modePaiement = signal<string>('wave');
  modes = [
    { valeur: 'wave', libelle: 'Wave' },
    { valeur: 'orange_money', libelle: 'Orange Money' },
    { valeur: 'free_money', libelle: 'Free Money' },
    { valeur: 'especes', libelle: 'Espèces' },
  ];
  panierOuvert = signal(false);

  produitsFiltres = computed(() => {
    const cat = this.categorieActive();
    const dispo = this.produits().filter((p) => p.disponible);
    if (cat === 'toutes') return dispo;
    return dispo.filter((p) => p.categorie === cat);
  });

  total = computed(() => this.panier().reduce((s, l) => s + l.produit.prix * l.quantite, 0));

  nbArticles = computed(() => this.panier().reduce((s, l) => s + l.quantite, 0));
  clientNom = signal<string>('');

  constructor(
    private produitsService: ProduitsService,
    private commandesService: CommandesService,
    private notifications: NotificationsService,
  ) {}

  ngOnInit() {
    this.produitsService.lister({ disponible: true }).subscribe({
      next: (data) => {
        this.produits.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.chargement.set(false);
        this.notifications.erreur('Impossible de charger le menu.');
      },
    });
    this.produitsService.categories().subscribe({
      next: (cats) => this.categories.set(cats),
    });
  }

  ajouter(produit: Produit) {
    // Vérifier le stock disponible
    const ligneExistante = this.panier().find((l) => l.produit.id_produit === produit.id_produit);
    const dejaAuPanier = ligneExistante ? ligneExistante.quantite : 0;
    if (dejaAuPanier >= produit.stock_actuel) {
      this.notifications.info(`Stock insuffisant pour ${produit.nom} (reste ${produit.stock_actuel})`);
      return;
    }
    this.panier.update((p) => {
      const existe = p.find((l) => l.produit.id_produit === produit.id_produit);
      if (existe) {
        return p.map((l) =>
          l.produit.id_produit === produit.id_produit ? { ...l, quantite: l.quantite + 1 } : l,
        );
      }
      return [...p, { produit, quantite: 1 }];
    });
  }

  retirer(idProduit: number) {
    this.panier.update((p) =>
      p
        .map((l) => (l.produit.id_produit === idProduit ? { ...l, quantite: l.quantite - 1 } : l))
        .filter((l) => l.quantite > 0),
    );
  }

  supprimerLigne(idProduit: number) {
    this.panier.update((p) => p.filter((l) => l.produit.id_produit !== idProduit));
  }

  viderPanier() {
    this.panier.set([]);
  }

  valider() {
    if (this.panier().length === 0) return;
    this.envoi.set(true);
    this.commandesService
      .creer({
        lignes: this.panier().map((l) => ({
          id_produit: l.produit.id_produit,
          quantite: l.quantite,
        })),
        mode_paiement: this.modePaiement(),
        client_nom: this.clientNom() || null,
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.notifications.succes('Commande enregistrée');
          this.viderPanier();
          this.clientNom.set('');
        },
        error: (err) => {
          this.envoi.set(false);
          this.notifications.erreur(err?.error?.detail ?? "La commande n'a pas pu être enregistrée.");
        },
      });
  }

}
