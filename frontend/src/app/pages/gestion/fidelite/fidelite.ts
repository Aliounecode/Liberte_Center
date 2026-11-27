import { Component, signal, computed, OnInit } from '@angular/core';
import { FideliteService, ClientFidelite } from '../../../core/services/fidelite';

@Component({
  selector: 'app-gestion-fidelite',
  standalone: true,
  imports: [],
  templateUrl: './fidelite.html',
  styleUrl: './fidelite.css',
})
export class GestionFidelite implements OnInit {
  clients = signal<ClientFidelite[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  // Quelques chiffres clés
  totalMembres = computed(() => this.clients().length);
  ambassadeurs = computed(() => this.clients().filter((c) => c.niveau === 'Ambassadeur').length);
  fideles = computed(() => this.clients().filter((c) => c.niveau === 'Fidèle').length);

  constructor(private fideliteService: FideliteService) {}

  ngOnInit() {
    this.fideliteService.classementClients().subscribe({
      next: (d) => {
        this.clients.set(d.clients);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger le classement.');
        this.chargement.set(false);
      },
    });
  }

  iconeNiveau(niveau: string): string {
    const map: Record<string, string> = { Membre: '🥉', Fidèle: '🥈', Ambassadeur: '🥇' };
    return map[niveau] ?? '⭐';
  }

  rang(index: number): string {
    if (index === 0) return '🏆';
    if (index === 1) return '🥈';
    if (index === 2) return '🥉';
    return String(index + 1);
  }
}
