import { Component, signal, effect, ElementRef, OnDestroy, inject, viewChild } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import {
  StatistiquesService,
  StatProduit,
  StatEspace,
  StatType,
  StatJour,
} from '../../../core/services/statistiques';
import { ThemeService } from '../../../core/services/theme';
import { Icone } from '../../../shared/icone/icone';
import Chart from 'chart.js/auto';

@Component({
  selector: 'app-gestion-statistiques',
  standalone: true,
  imports: [DecimalPipe, Icone],
  templateUrl: './statistiques.html',
  styleUrl: './statistiques.css',
})
export class GestionStatistiques implements OnDestroy {
  private statsService = inject(StatistiquesService);
  private theme = inject(ThemeService);

  produits = signal<StatProduit[]>([]);
  espaces = signal<StatEspace[]>([]);
  typesLocation = signal<StatType[]>([]);
  resaParJour = signal<StatJour[]>([]);
  cmdParJour = signal<StatJour[]>([]);
  chargement = signal(true);

  produitTop = signal<string>('—');
  espaceTop = signal<string>('—');
  jourTop = signal<string>('—');

  private nomsJours = ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'];

  private canvasProduits = viewChild<ElementRef<HTMLCanvasElement>>('graphProduits');
  private canvasTypes = viewChild<ElementRef<HTMLCanvasElement>>('graphTypes');
  private canvasActivite = viewChild<ElementRef<HTMLCanvasElement>>('graphActivite');
  private graphiques: Chart[] = [];

  constructor() {
    this.statsService.produits().subscribe({
      next: (data) => {
        this.produits.set(data.produits);
        if (data.produits.length > 0 && data.produits[0].quantite_vendue > 0) {
          this.produitTop.set(data.produits[0].nom);
        }
      },
    });
    this.statsService.espaces().subscribe({
      next: (data) => {
        this.espaces.set(data.espaces);
        this.typesLocation.set(data.types_location);
        if (data.espaces.length > 0 && data.espaces[0].nb_reservations > 0) {
          this.espaceTop.set(data.espaces[0].nom);
        }
      },
    });
    this.statsService.activite().subscribe({
      next: (data) => {
        this.resaParJour.set(data.reservations_par_jour);
        this.cmdParJour.set(data.commandes_par_jour);
        if (data.reservations_par_jour.length > 0) {
          const top = [...data.reservations_par_jour].sort((a, b) => b.nombre - a.nombre)[0];
          this.jourTop.set(this.nomsJours[top.jour]);
        }
        this.chargement.set(false);
      },
      error: () => this.chargement.set(false),
    });

    // Redessine quand les données ou le thème (jour/nuit) changent
    effect(() => {
      this.theme.version();
      this.produits();
      this.typesLocation();
      this.resaParJour();
      this.cmdParJour();
      const cp = this.canvasProduits();
      const ct = this.canvasTypes();
      const ca = this.canvasActivite();
      if (!cp || !ct || !ca) return;
      this.detruire();
      const c = this.couleurs();
      Chart.defaults.font.family = c.police;
      Chart.defaults.color = c.encreDouce;
      this.graphiques = [
        this.graphProduits(cp.nativeElement, c),
        this.graphTypes(ct.nativeElement, c),
        this.graphActivite(ca.nativeElement, c),
      ];
    });
  }

  ngOnDestroy() {
    this.detruire();
  }

  private detruire() {
    this.graphiques.forEach((g) => g.destroy());
    this.graphiques = [];
  }

  /** Lit les couleurs du thème courant depuis les variables CSS. */
  private couleurs() {
    const s = getComputedStyle(document.documentElement);
    const v = (nom: string) => s.getPropertyValue(nom).trim();
    return {
      primaire: v('--primaire'),
      accent: v('--accent'),
      succes: v('--succes'),
      attente: v('--attente'),
      encreDouce: v('--encre-douce'),
      trait: v('--trait'),
      surface: v('--surface'),
      police: v('--police-texte').split(',')[0].replace(/['"]/g, '') || 'sans-serif',
    };
  }

  private graphProduits(canvas: HTMLCanvasElement, c: ReturnType<typeof this.couleurs>) {
    const top5 = this.produits().slice(0, 5);
    return new Chart(canvas, {
      type: 'bar',
      data: {
        labels: top5.map((p) => p.nom),
        datasets: [
          {
            label: 'Quantité vendue',
            data: top5.map((p) => p.quantite_vendue),
            backgroundColor: c.primaire,
            borderRadius: 10,
            borderSkipped: false,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: 'y',
        plugins: { legend: { display: false } },
        scales: {
          x: { beginAtZero: true, grid: { color: c.trait }, border: { display: false } },
          y: { grid: { display: false }, border: { display: false } },
        },
      },
    });
  }

  private graphTypes(canvas: HTMLCanvasElement, c: ReturnType<typeof this.couleurs>) {
    const libelles: Record<string, string> = {
      demi_journee: 'Demi-journée',
      journee: 'Journée',
      mois: 'Mensuel',
    };
    return new Chart(canvas, {
      type: 'doughnut',
      data: {
        labels: this.typesLocation().map((t) => libelles[t.type] ?? t.type),
        datasets: [
          {
            data: this.typesLocation().map((t) => t.nombre),
            backgroundColor: [c.attente, c.primaire, c.succes],
            borderColor: c.surface,
            borderWidth: 4,
            hoverOffset: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '66%',
        plugins: { legend: { position: 'bottom', labels: { usePointStyle: true, padding: 16 } } },
      },
    });
  }

  private graphActivite(canvas: HTMLCanvasElement, c: ReturnType<typeof this.couleurs>) {
    const ordre = [1, 2, 3, 4, 5, 6, 0];
    const labels = ordre.map((j) => this.nomsJours[j].slice(0, 3));
    const resaData = ordre.map((j) => this.resaParJour().find((r) => r.jour === j)?.nombre ?? 0);
    const cmdData = ordre.map((j) => this.cmdParJour().find((x) => x.jour === j)?.nombre ?? 0);
    return new Chart(canvas, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          { label: 'Réservations', data: resaData, backgroundColor: c.accent, borderRadius: 8 },
          { label: 'Commandes café', data: cmdData, backgroundColor: c.attente, borderRadius: 8 },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: 'bottom', labels: { usePointStyle: true, padding: 16 } } },
        scales: {
          y: { beginAtZero: true, grid: { color: c.trait }, border: { display: false } },
          x: { grid: { display: false }, border: { display: false } },
        },
      },
    });
  }
}
