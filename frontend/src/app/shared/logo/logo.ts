import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/** Marque Liberté Center : une hirondelle prenant son envol + nom. */
@Component({
  selector: 'app-logo',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <span class="logo" [class.sur-sombre]="surSombre()">
      <svg class="marque" viewBox="0 0 36 36" aria-hidden="true">
        <rect width="36" height="36" rx="11" fill="url(#lc-fond)" />
        <path
          d="M5.5 13.5c5 0 9.2 2.9 12.5 9 3.3-6.100 7.500-9 12.500-9-2.600 6.500-7 10.200-12.500 15.500C12.500 23.700 8.100 20 5.500 13.500z"
          fill="#fff"
        />
        <circle cx="26.500" cy="8.500" r="2.600" fill="#ff7aa8" />
        <defs>
          <linearGradient id="lc-fond" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
            <stop stop-color="#2a31a0" />
            <stop offset="1" stop-color="#0d1040" />
          </linearGradient>
        </defs>
      </svg>
      @if (!compact()) {
        <span class="mot">
          <b>Liberté Center</b>
          @if (sousTitre()) {
            <small>{{ sousTitre() }}</small>
          }
        </span>
      }
    </span>
  `,
  styles: `
    .logo { display: inline-flex; align-items: center; gap: 0.7rem; color: var(--encre); }
    .logo.sur-sombre { color: #fff; }
    .marque { width: 2.3rem; height: 2.3rem; flex: none; filter: drop-shadow(0 6px 10px rgb(13 16 64 / 0.25)); }
    .mot { display: grid; line-height: 1.1; }
    b { font-family: var(--police-titre); font-weight: 800; font-size: 1.12rem; letter-spacing: -0.02em; }
    small { font-size: 0.74rem; font-weight: 600; opacity: 0.65; margin-top: 2px; }
  `,
})
export class Logo {
  sousTitre = input('');
  compact = input(false);
  surSombre = input(false);
}
