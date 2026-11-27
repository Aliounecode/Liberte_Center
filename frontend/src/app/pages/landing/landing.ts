import { Component, signal, OnInit } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { Router } from '@angular/router';
import { EspacesService } from '../../core/services/espaces';
import { Espace } from '../../core/models/espace';

@Component({
  selector: 'app-landing',
  standalone: true,
  imports: [DecimalPipe],
  templateUrl: './landing.html',
  styleUrl: './landing.css',
})
export class Landing implements OnInit {
  espaces = signal<Espace[]>([]);
  chargement = signal(true);

  constructor(
    private espacesService: EspacesService,
    private router: Router,
  ) {}

  ngOnInit() {
    this.espacesService.lister({ disponible: true }).subscribe({
      next: (data) => {
        this.espaces.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.chargement.set(false);
      },
    });
  }

  // Clic sur "Réserver" -> redirige vers la connexion
  versConnexion() {
    this.router.navigate(['/connexion']);
  }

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
