import { Injectable, signal } from '@angular/core';

export type Theme = 'jour' | 'nuit';
const CLE_THEME = 'lc_theme';

/** Thème clair/sombre : mémorisé, sinon suit la préférence du système. */
@Injectable({ providedIn: 'root' })
export class ThemeService {
  theme = signal<Theme>(this.initial());
  /** Incrémenté à chaque changement : permet aux graphiques de se redessiner. */
  version = signal(0);

  constructor() {
    this.appliquer(this.theme());
  }

  basculer(): void {
    const suivant: Theme = this.theme() === 'jour' ? 'nuit' : 'jour';
    this.theme.set(suivant);
    this.appliquer(suivant);
    try {
      localStorage.setItem(CLE_THEME, suivant);
    } catch {
      /* stockage indisponible : le choix vaut pour la session */
    }
    this.version.update((v) => v + 1);
  }

  private initial(): Theme {
    try {
      const stocke = localStorage.getItem(CLE_THEME);
      if (stocke === 'jour' || stocke === 'nuit') return stocke;
    } catch {
      /* ignoré */
    }
    return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'nuit' : 'jour';
  }

  private appliquer(theme: Theme): void {
    document.documentElement.setAttribute('data-theme', theme);
  }
}
