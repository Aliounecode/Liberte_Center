import { ChangeDetectionStrategy, Component, DestroyRef, inject, input, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterLinkActive } from '@angular/router';
import { filter } from 'rxjs';
import { AuthService } from '../../core/services/auth';
import { ThemeService } from '../../core/services/theme';
import { DateJour } from '../date-jour/date-jour';
import { Icone } from '../icone/icone';
import { Logo } from '../logo/logo';

export interface LienNav {
  chemin: string;
  libelle: string;
  icone: string;
  /** Pastille de comptage (ex. paiements à vérifier). */
  compteur?: number;
}
export interface GroupeNav {
  titre?: string;
  liens: LienNav[];
}

const CLE_REDUIT = 'lc_menu_reduit';

/**
 * Coque commune de l'espace personnel (gestion, restaurant, administration) :
 * menu latéral rétractable sur ordinateur, tiroir sur mobile, bascule de thème, carte utilisateur.
 */
@Component({
  selector: 'app-shell-personnel',
  standalone: true,
  imports: [RouterLink, RouterLinkActive, Icone, Logo, DateJour],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './shell-personnel.html',
  styleUrl: './shell-personnel.css',
})
export class ShellPersonnel {
  sousTitre = input('');
  roleLibelle = input('');
  groupes = input.required<GroupeNav[]>();

  auth = inject(AuthService);
  theme = inject(ThemeService);
  private router = inject(Router);

  reduit = signal(this.lireReduit());
  tiroirOuvert = signal(false);

  constructor() {
    this.router.events
      .pipe(
        filter((e) => e instanceof NavigationEnd),
        takeUntilDestroyed(inject(DestroyRef)),
      )
      .subscribe(() => this.tiroirOuvert.set(false));
  }

  basculerReduit(): void {
    this.reduit.update((v) => !v);
    try {
      localStorage.setItem(CLE_REDUIT, this.reduit() ? '1' : '0');
    } catch {
      /* ignoré */
    }
  }

  deconnexion(): void {
    this.auth.deconnexion();
    this.router.navigate(['/connexion']);
  }

  private lireReduit(): boolean {
    try {
      return localStorage.getItem(CLE_REDUIT) === '1';
    } catch {
      return false;
    }
  }
}
