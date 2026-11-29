import { ChangeDetectionStrategy, Component, ElementRef, HostListener, inject } from '@angular/core';

/**
 * Scène signature « Envol » : crépuscule sur l'Atlantique, baobab, hirondelles qui s'envolent.
 * Remplit son parent (position absolue). Parallaxe légère au pointeur (désactivée si
 * l'utilisateur préfère réduire les animations).
 */
@Component({
  selector: 'app-ciel',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './ciel.html',
  styleUrl: './ciel.css',
})
export class Ciel {
  private hote = inject<ElementRef<HTMLElement>>(ElementRef);
  private attente = false;
  private reduit = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;

  /** Hirondelles : décalage final (dx, dy), échelle, délai, durée de battement. */
  oiseaux = [
    { x: 1060, y: 640, dx: -520, dy: -330, s: 1.78, d: 0.3, b: 0.55 },
    { x: 1090, y: 650, dx: -250, dy: -470, s: 1.4, d: 0.55, b: 0.62 },
    { x: 1040, y: 655, dx: -820, dy: -230, s: 1.16, d: 0.8, b: 0.5 },
    { x: 1100, y: 630, dx: 60, dy: -420, s: 1.55, d: 1.05, b: 0.58 },
    { x: 1070, y: 660, dx: -560, dy: -540, s: 0.93, d: 1.3, b: 0.66 },
    { x: 1085, y: 640, dx: -1000, dy: -360, s: 1.24, d: 1.55, b: 0.52 },
    { x: 1095, y: 645, dx: 330, dy: -300, s: 1.08, d: 1.8, b: 0.6 },
    { x: 1065, y: 650, dx: -380, dy: -600, s: 0.85, d: 2.05, b: 0.64 },
    { x: 1105, y: 635, dx: 180, dy: -540, s: 1.32, d: 2.3, b: 0.57 },
  ];

  etoiles = Array.from({ length: 38 }, (_, i) => ({
    x: (i * 211) % 1600,
    y: (i * 97) % 330,
    r: 0.8 + ((i * 7) % 5) * 0.35,
    d: (i % 7) * 0.6,
  }));

  reflets = Array.from({ length: 11 }, (_, i) => ({
    y: 640 + i * 24,
    l: 90 + i * 34,
    d: i * 0.25,
    o: ((i * 37) % 21) - 10,
  }));

  @HostListener('window:pointermove', ['$event'])
  deplacer(e: PointerEvent): void {
    if (this.reduit || this.attente) return;
    this.attente = true;
    requestAnimationFrame(() => {
      const el = this.hote.nativeElement;
      el.style.setProperty('--px', ((e.clientX / window.innerWidth - 0.5) * 2).toFixed(3));
      el.style.setProperty('--py', ((e.clientY / window.innerHeight - 0.5) * 2).toFixed(3));
      this.attente = false;
    });
  }
}
