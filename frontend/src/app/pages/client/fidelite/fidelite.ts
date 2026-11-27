import { Component, signal, computed, OnInit } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FideliteService, MesPoints } from '../../../core/services/fidelite';

@Component({
  selector: 'app-fidelite',
  standalone: true,
  imports: [DatePipe],
  templateUrl: './fidelite.html',
  styleUrl: './fidelite.css',
})
export class Fidelite implements OnInit {
  data = signal<MesPoints | null>(null);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  // Progression vers le prochain niveau (en %)
  progression = computed(() => {
    const d = this.data();
    if (!d || d.niveau.prochain_seuil === null) return 100;
    return Math.min(Math.round((d.points / d.niveau.prochain_seuil) * 100), 100);
  });

  pointsRestants = computed(() => {
    const d = this.data();
    if (!d || d.niveau.prochain_seuil === null) return 0;
    return Math.max(d.niveau.prochain_seuil - d.points, 0);
  });

  constructor(private fideliteService: FideliteService) {}

  ngOnInit() {
    this.fideliteService.mesPoints().subscribe({
      next: (d) => {
        this.data.set(d);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger vos points.');
        this.chargement.set(false);
      },
    });
  }

  iconeNiveau(cle: string): string {
    const map: Record<string, string> = { membre: '🥉', fidele: '🥈', ambassadeur: '🥇' };
    return map[cle] ?? '⭐';
  }
}
