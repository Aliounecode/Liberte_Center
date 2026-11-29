import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

/**
 * Visuel de repli généré (quand un espace ou un produit n'a pas encore de photo).
 * Composition d'arches et de cercles, déterministe : même graine = même motif.
 */
@Component({
  selector: 'app-motif',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { style: 'position:absolute;inset:0;display:block' },
  template: `
    <svg viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <rect width="400" height="300" [attr.fill]="p().fond" />
      <circle [attr.cx]="p().cx" cy="96" r="70" [attr.fill]="p().soleil" opacity="0.95" />
      <path d="M-20 300V190a70 70 0 0 1 140 0v110z" [attr.fill]="p().a" />
      <path d="M110 300V150a60 60 0 0 1 120 0v150z" [attr.fill]="p().b" />
      <path d="M220 300V200a55 55 0 0 1 110 0v100z" [attr.fill]="p().c" />
      <path d="M320 300V170a50 50 0 0 1 100 0v130z" [attr.fill]="p().a" opacity="0.85" />
      <path d="M0 262h400v38H0z" fill="#000" opacity="0.18" />
    </svg>
  `,
  styles: `svg { width: 100%; height: 100%; }`,
})
export class Motif {
  graine = input<string | number>('');

  private static PALETTES = [
    { fond: '#0d1040', soleil: '#ff7aa8', a: '#2a31a0', b: '#e11d63', c: '#3fe0b0' },
    { fond: '#161b66', soleil: '#ffb52e', a: '#0d1040', b: '#3fe0b0', c: '#e11d63' },
    { fond: '#2a1055', soleil: '#3fe0b0', a: '#161b66', b: '#ff7aa8', c: '#ffb52e' },
    { fond: '#0b2a4a', soleil: '#ffb52e', a: '#2a31a0', b: '#3fe0b0', c: '#ff7aa8' },
    { fond: '#3a0c3a', soleil: '#ffb52e', a: '#161b66', b: '#e11d63', c: '#8d95ff' },
  ];

  p = computed(() => {
    const texte = String(this.graine());
    let hash = 0;
    for (let i = 0; i < texte.length; i++) hash = (hash * 31 + texte.charCodeAt(i)) >>> 0;
    const palette = Motif.PALETTES[hash % Motif.PALETTES.length];
    return { ...palette, cx: 90 + (hash % 5) * 55 };
  });
}
