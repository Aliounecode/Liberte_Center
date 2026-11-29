import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { srcsetOptimise, urlOptimisee } from '../../core/utils/cloudinary';

/**
 * Image responsive avec chargement différé et fondu à l'apparition.
 * Optimise automatiquement les URLs Cloudinary (format/qualité auto + srcset).
 * À placer dans un conteneur positionné (ex. .visuel) : l'image remplit son parent.
 */
@Component({
  selector: 'app-image',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { style: 'position:absolute;inset:0;display:block' },
  template: `
    @if (url() && !echec()) {
      <img
        class="fondu-image"
        [class.charge]="chargee()"
        [src]="source()"
        [attr.srcset]="jeu()"
        [attr.sizes]="tailles()"
        [alt]="alt()"
        [attr.loading]="prioritaire() ? 'eager' : 'lazy'"
        decoding="async"
        (load)="chargee.set(true)"
        (error)="echec.set(true)"
      />
    }
  `,
  styles: `
    img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  `,
})
export class Image {
  url = input<string | null | undefined>(null);
  alt = input('');
  largeur = input(800);
  tailles = input('(min-width: 900px) 33vw, 100vw');
  prioritaire = input(false);

  chargee = signal(false);
  echec = signal(false);
  source = computed(() => urlOptimisee(this.url(), this.largeur()));
  jeu = computed(() => srcsetOptimise(this.url()));
}
