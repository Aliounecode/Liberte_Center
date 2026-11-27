import { Component, signal, OnInit, AfterViewInit, ElementRef, viewChild } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import {
  StatistiquesService,
  StatProduit,
  StatEspace,
  StatType,
  StatJour,
} from '../../../core/services/statistiques';
import Chart from 'chart.js/auto';

@Component({
  selector: 'app-gestion-statistiques',
  standalone: true,
  imports: [DecimalPipe],
  templateUrl: './statistiques.html',
  styleUrl: './statistiques.css',
})
export class GestionStatistiques implements OnInit {
  produits = signal<StatProduit[]>([]);
  espaces = signal<StatEspace[]>([]);
  typesLocation = signal<StatType[]>([]);
  resaParJour = signal<StatJour[]>([]);
  cmdParJour = signal<StatJour[]>([]);
  chargement = signal(true);

  // Chiffres clés calculés
  produitTop = signal<string>('—');
  espaceTop = signal<string>('—');
  jourTop = signal<string>('—');

  private nomsJours = ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'];

  constructor(private statsService: StatistiquesService) {}

  ngOnInit() {
    // Charger les 3 sources en parallèle
    this.statsService.produits().subscribe({
      next: (data) => {
        this.produits.set(data.produits);
        if (data.produits.length > 0 && data.produits[0].quantite_vendue > 0) {
          this.produitTop.set(data.produits[0].nom);
        }
        this.dessinerGraphProduits();
      },
    });

    this.statsService.espaces().subscribe({
      next: (data) => {
        this.espaces.set(data.espaces);
        this.typesLocation.set(data.types_location);
        if (data.espaces.length > 0 && data.espaces[0].nb_reservations > 0) {
          this.espaceTop.set(data.espaces[0].nom);
        }
        this.dessinerGraphTypes();
      },
    });

    this.statsService.activite().subscribe({
      next: (data) => {
        this.resaParJour.set(data.reservations_par_jour);
        this.cmdParJour.set(data.commandes_par_jour);
        // Jour le plus actif (réservations)
        if (data.reservations_par_jour.length > 0) {
          const top = [...data.reservations_par_jour].sort((a, b) => b.nombre - a.nombre)[0];
          this.jourTop.set(this.nomsJours[top.jour]);
        }
        this.dessinerGraphActivite();
        this.chargement.set(false);
      },
      error: () => this.chargement.set(false),
    });
  }

  private dessinerGraphProduits() {
    const canvas = document.getElementById('graphProduits') as HTMLCanvasElement;
    if (!canvas) return;
    const top5 = this.produits().slice(0, 5);
    new Chart(canvas, {
      type: 'bar',
      data: {
        labels: top5.map((p) => p.nom),
        datasets: [
          {
            label: 'Quantité vendue',
            data: top5.map((p) => p.quantite_vendue),
            backgroundColor: '#c75c33',
            borderRadius: 8,
          },
        ],
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true } },
      },
    });
  }

  private dessinerGraphTypes() {
    const canvas = document.getElementById('graphTypes') as HTMLCanvasElement;
    if (!canvas) return;
    const libelles: Record<string, string> = {
      demi_journee: 'Demi-journée',
      journee: 'Journée',
      mois: 'Mensuel',
    };
    new Chart(canvas, {
      type: 'doughnut',
      data: {
        labels: this.typesLocation().map((t) => libelles[t.type] ?? t.type),
        datasets: [
          {
            data: this.typesLocation().map((t) => t.nombre),
            backgroundColor: ['#d99a3a', '#c75c33', '#2f5d4f'],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        plugins: { legend: { position: 'bottom' } },
      },
    });
  }

  private dessinerGraphActivite() {
    const canvas = document.getElementById('graphActivite') as HTMLCanvasElement;
    if (!canvas) return;
    // Construire un tableau ordonné Lundi->Dimanche
    const ordre = [1, 2, 3, 4, 5, 6, 0];
    const labels = ordre.map((j) => this.nomsJours[j].slice(0, 3));
    const resaData = ordre.map((j) => this.resaParJour().find((r) => r.jour === j)?.nombre ?? 0);
    const cmdData = ordre.map((j) => this.cmdParJour().find((c) => c.jour === j)?.nombre ?? 0);

    new Chart(canvas, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          { label: 'Réservations', data: resaData, backgroundColor: '#2f5d4f', borderRadius: 6 },
          { label: 'Commandes café', data: cmdData, backgroundColor: '#d99a3a', borderRadius: 6 },
        ],
      },
      options: {
        responsive: true,
        plugins: { legend: { position: 'bottom' } },
        scales: { y: { beginAtZero: true } },
      },
    });
  }
}
