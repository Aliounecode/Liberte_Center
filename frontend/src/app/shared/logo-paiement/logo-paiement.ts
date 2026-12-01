import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { Icone } from '../icone/icone';
import { libelleModePaiement } from '../../core/utils/statuts';

/**
 * Pastille de moyen de paiement : logo Wave / Orange Money (frontend/public/images/paiement),
 * ou icône pour les autres moyens.
 * Usage : <app-logo-paiement mode="wave" [taille]="44" />
 */
@Component({
  selector: 'app-logo-paiement',
  standalone: true,
  imports: [Icone],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (source(); as src) {
      <img class="lp" [src]="src" [alt]="libelle()" [style.width.px]="taille()" [style.height.px]="taille()" loading="lazy" />
    } @else {
      <span class="lp lp-icone" [style.width.px]="taille()" [style.height.px]="taille()" [attr.title]="libelle()">
        <app-icone [nom]="mode() === 'especes' ? 'argent' : 'carte'" [taille]="taille() * 0.5" />
      </span>
    }
  `,
  styles: `
    :host { display: inline-flex; flex: none; }
    .lp { border-radius: 28%; object-fit: cover; box-shadow: 0 0 0 1px var(--trait); background: #fff; }
    .lp-icone { display: inline-grid; place-items: center; background: var(--neutre-fond); color: var(--encre-douce); }
  `,
})
export class LogoPaiement {
  mode = input.required<string>();
  taille = input(44);

  libelle = computed(() => libelleModePaiement(this.mode()));
  source = computed(() => {
    switch (this.mode()) {
      case 'wave':
        return '/images/paiement/wave.png';
      case 'orange_money':
        return '/images/paiement/orange-money.png';
      default:
        return null;
    }
  });
}
