import { DecimalPipe } from '@angular/common';
import { Component, ElementRef, OnInit, computed, inject, signal, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Espace } from '../../core/models/espace';
import { AuthService } from '../../core/services/auth';
import { EspacesService } from '../../core/services/espaces';
import { Produit, ProduitsService } from '../../core/services/produits';
import { ThemeService } from '../../core/services/theme';
import { Ciel } from '../../shared/ciel/ciel';
import { Icone } from '../../shared/icone/icone';
import { EvenementsPublics } from '../../shared/evenements-publics/evenements-publics';
import { Image } from '../../shared/image/image';
import { Logo } from '../../shared/logo/logo';
import { Motif } from '../../shared/motif/motif';

interface RubriqueMenu {
  categorie: string;
  produits: Produit[];
}

@Component({
  selector: 'app-landing',
  standalone: true,
  imports: [DecimalPipe, RouterLink, Ciel, EvenementsPublics, Icone, Image, Logo, Motif],
  templateUrl: './landing.html',
  styleUrl: './landing.css',
})
export class Landing implements OnInit {
  private espacesService = inject(EspacesService);
  private produitsService = inject(ProduitsService);
  auth = inject(AuthService);
  theme = inject(ThemeService);

  espaces = signal<Espace[]>([]);
  produits = signal<Produit[]>([]);
  chargement = signal(true);
  filtre = signal<string>('tous');
  rail = viewChild<ElementRef<HTMLElement>>('rail');

  /** Destination du bouton principal selon que la personne est déjà connectée ou non. */
  destination = computed(() => {
    switch (this.auth.role()) {
      case 'admin':
        return '/admin';
      case 'gestionnaire':
        return '/gestion';
      case 'vendeur':
        return '/restaurant';
      case 'client':
        return '/app/espaces';
      default:
        return '/connexion';
    }
  });

  types = computed(() => ['tous', ...new Set(this.espaces().map((e) => e.type))]);
  espacesFiltres = computed(() =>
    this.filtre() === 'tous' ? this.espaces() : this.espaces().filter((e) => e.type === this.filtre()),
  );
  apercuDispo = computed(() => this.espaces().slice(0, 3));

  menu = computed<RubriqueMenu[]>(() => {
    const groupes = new Map<string, Produit[]>();
    for (const p of this.produits()) {
      groupes.set(p.categorie, [...(groupes.get(p.categorie) ?? []), p]);
    }
    return [...groupes.entries()].map(([categorie, produits]) => ({ categorie, produits }));
  });

  ngOnInit(): void {
    this.espacesService.lister({ disponible: true }).subscribe({
      next: (data) => {
        this.espaces.set(data);
        this.chargement.set(false);
      },
      error: () => this.chargement.set(false),
    });
    this.produitsService.lister({ disponible: true }).subscribe({
      next: (data) => this.produits.set(data),
      error: () => this.produits.set([]),
    });
  }

  defiler(sens: 1 | -1): void {
    const el = this.rail()?.nativeElement;
    if (el) el.scrollBy({ left: sens * Math.min(el.clientWidth * 0.8, 420), behavior: 'smooth' });
  }

  equipements(espace: Espace): string[] {
    return (espace.equipements ?? '')
      .split(',')
      .map((e) => e.trim())
      .filter(Boolean)
      .slice(0, 3);
  }

  libelleType(type: string): string {
    if (type === 'tous') return 'Tous les espaces';
    const texte = type.replace(/_/g, ' ');
    return texte.charAt(0).toUpperCase() + texte.slice(1);
  }
}
