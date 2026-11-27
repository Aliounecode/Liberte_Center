import { Component, signal, OnInit } from '@angular/core';
import { EspacesService } from '../../../core/services/espaces';
import { Espace } from '../../../core/models/espace';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-espaces',
  standalone: true,
  imports: [DecimalPipe, RouterLink],
  templateUrl: './espaces.html',
  styleUrl: './espaces.css',
})
export class Espaces implements OnInit {
  espaces = signal<Espace[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  constructor(private espacesService: EspacesService) {}

  ngOnInit() {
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

  // Petit helper pour choisir une icône selon le type
  icone(type: string): string {
    const t = type.toLowerCase();
    if (t.includes('bureau')) return '🪑';
    if (t.includes('reunion') || t.includes('réunion')) return '👥';
    if (t.includes('open')) return '🌐';
    if (t.includes('studio')) return '🎨';
    if (t.includes('conf')) return '✦';
    return '🏢';
  }
}
