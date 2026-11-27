import { Component, signal, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { DashboardService, StatistiquesGenerales } from '../../../core/services/dashboard';
import { AuthService } from '../../../core/services/auth';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [DecimalPipe],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.css',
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
}
