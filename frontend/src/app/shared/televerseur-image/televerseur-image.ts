import { ChangeDetectionStrategy, Component, computed, inject, input, output, signal } from '@angular/core';
import { NotificationsService } from '../../core/services/notifications';
import { Icone } from '../icone/icone';
import { Image } from '../image/image';
import { Motif } from '../motif/motif';

const TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const TAILLE_MAX_MO = 5;

/**
 * Zone de dépôt d'image (glisser-déposer ou parcourir) avec aperçu immédiat.
 * Le composant ne parle pas à l'API : il émet le fichier choisi et c'est le parent qui téléverse
 * (utile aussi à la création, quand l'élément n'a pas encore d'identifiant).
 *
 * <app-televerseur-image [urlActuelle]="espace.photo_url" [enCours]="envoi()"
 *    (fichierChoisi)="onFichier($event)" (retire)="onRetirer()" />
 */
@Component({
  selector: 'app-televerseur-image',
  standalone: true,
  imports: [Icone, Image, Motif],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './televerseur-image.html',
  styleUrl: './televerseur-image.css',
})
export class TeleverseurImage {
  urlActuelle = input<string | null | undefined>(null);
  graine = input<string | number>('');
  enCours = input(false);
  libelle = input('Photo');

  fichierChoisi = output<File>();
  retire = output<void>();

  private notifications = inject(NotificationsService);
  survol = signal(false);
  apercuLocal = signal<string | null>(null);
  apercu = computed(() => this.apercuLocal() ?? this.urlActuelle() ?? null);

  choisir(evenement: Event): void {
    const entree = evenement.target as HTMLInputElement;
    const fichier = entree.files?.[0];
    if (fichier) this.traiter(fichier);
    entree.value = '';
  }

  deposer(evenement: DragEvent): void {
    evenement.preventDefault();
    this.survol.set(false);
    const fichier = evenement.dataTransfer?.files?.[0];
    if (fichier) this.traiter(fichier);
  }

  survolDeposer(evenement: DragEvent): void {
    evenement.preventDefault();
    this.survol.set(true);
  }

  retirerImage(): void {
    this.apercuLocal.set(null);
    this.retire.emit();
  }

  /** Efface l'aperçu local (le parent a fini d'envoyer ou a annulé). */
  reinitialiser(): void {
    this.apercuLocal.set(null);
  }

  private traiter(fichier: File): void {
    if (!TYPES.includes(fichier.type)) {
      this.notifications.erreur('Format non supporté : utilisez une image JPEG, PNG ou WebP.');
      return;
    }
    if (fichier.size > TAILLE_MAX_MO * 1024 * 1024) {
      this.notifications.erreur(`Image trop lourde : ${TAILLE_MAX_MO} Mo maximum.`);
      return;
    }
    this.apercuLocal.set(URL.createObjectURL(fichier));
    this.fichierChoisi.emit(fichier);
  }
}
