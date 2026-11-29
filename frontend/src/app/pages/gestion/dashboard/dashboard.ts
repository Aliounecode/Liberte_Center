import { Component, signal, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { DashboardService, StatistiquesGenerales } from '../../../core/services/dashboard';
import { AuthService } from '../../../core/services/auth';
import { RouterLink } from '@angular/router';
import { Icone } from '../../../shared/icone/icone';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [DecimalPipe, Icone, RouterLink],
  templateUrl: './dashboard.html',
})
export class Dashboard implements OnInit {
  stats = signal<StatistiquesGenerales | null>(null);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  constructor(
    private dashboardService: DashboardService,
    public auth: AuthService,
  ) {}

  ngOnInit() {
    this.dashboardService.statistiques().subscribe({
      next: (data) => {
        this.stats.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger les statistiques.');
        this.chargement.set(false);
      },
    });
  }

  tauxOccupation(s: StatistiquesGenerales): number {
    if (!s.total_espaces) return 0;
    return Math.round(((s.total_espaces - s.espaces_disponibles) / s.total_espaces) * 100);
  }
}
