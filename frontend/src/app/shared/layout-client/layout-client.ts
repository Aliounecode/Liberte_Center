import { Component, ElementRef, HostListener, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/services/auth';
import { ThemeService } from '../../core/services/theme';
import { Icone } from '../icone/icone';
import { Logo } from '../logo/logo';

@Component({
  selector: 'app-layout-client',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, Icone, Logo],
  templateUrl: './layout-client.html',
  styleUrl: './layout-client.css',
})
export class LayoutClient {
  auth = inject(AuthService);
  theme = inject(ThemeService);
  private router = inject(Router);
  private hote = inject<ElementRef<HTMLElement>>(ElementRef);

  menuOuvert = signal(false);

  liens = [
    { chemin: '/app/espaces', libelle: 'Espaces', icone: 'batiment' },
    { chemin: '/app/mes-reservations', libelle: 'Mes réservations', icone: 'calendrier' },
    { chemin: '/app/evenements', libelle: 'Événements', icone: 'etincelle' },
    { chemin: '/app/fidelite', libelle: 'Fidélité', icone: 'trophee' },
  ];

  /** Ferme le menu du compte quand on clique ailleurs. */
  @HostListener('document:click', ['$event'])
  clicExterieur(e: MouseEvent): void {
    if (!this.hote.nativeElement.querySelector('.compte')?.contains(e.target as Node)) {
      this.menuOuvert.set(false);
    }
  }

  deconnexion(): void {
    this.auth.deconnexion();
    this.router.navigate(['/connexion']);
  }
}
