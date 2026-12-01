import { DatePipe, DecimalPipe, Location } from '@angular/common';
import {
  ChangeDetectionStrategy, Component, DestroyRef, ElementRef, afterNextRender, computed, effect, inject,
  input, signal, viewChild,
} from '@angular/core';
import { Title } from '@angular/platform-browser';
import { RouterLink } from '@angular/router';
import { Evenement, libelleTypeEvenement } from '../../core/models/evenement';
import { EvenementsService } from '../../core/services/evenements';
import { NotificationsService } from '../../core/services/notifications';
import { Icone } from '../../shared/icone/icone';
import { Image } from '../../shared/image/image';
import { Logo } from '../../shared/logo/logo';
import { ModaleInscription } from '../../shared/modale-inscription/modale-inscription';
import { Motif } from '../../shared/motif/motif';

/** Page publique de détail d'un événement : la photo sert de fond d'écran au hero. */
@Component({
  selector: 'app-page-evenement',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [DatePipe, DecimalPipe, RouterLink, Icone, Image, Logo, ModaleInscription, Motif],
  templateUrl: './evenement.html',
  styleUrl: './evenement.css',
})
export class PageEvenement {
  private service = inject(EvenementsService);
  private notifications = inject(NotificationsService);
  private titre = inject(Title);
  private destroyRef = inject(DestroyRef);

  /** Paramètre de route :id (withComponentInputBinding), sinon lu depuis l'URL. */
  id = input<string>();
  private fond = viewChild<ElementRef<HTMLElement>>('fond');

  evenement = signal<Evenement | null>(null);
  chargement = signal(true);
  introuvable = signal(false);
  inscription = signal(false);

  libelleType = computed(() => {
    const e = this.evenement();
    return e ? libelleTypeEvenement(e.type) : '';
  });
  termine = computed(() => this.evenement()?.statut === 'terminee');
  complet = computed(() => this.evenement()?.places_restantes === 0);
  inscriptionPossible = computed(() => {
    const e = this.evenement();
    return !!e && e.statut !== 'terminee' && e.inscription_ouverte && !this.complet();
  });
  libelleStatut = computed(() => {
    const e = this.evenement();
    return e ? { en_cours: 'En cours', a_venir: 'À venir', terminee: 'Terminée' }[e.statut] : '';
  });
  tonStatut = computed(() => {
    const e = this.evenement();
    return e ? { en_cours: 'succes', a_venir: 'info', terminee: '' }[e.statut] : '';
  });
  remplissage = computed(() => {
    const e = this.evenement();
    if (!e || e.places_max === null) return null;
    return Math.min(100, Math.round((e.places_prises / e.places_max) * 100));
  });
  memeJour = computed(() => {
    const e = this.evenement();
    return !!e && e.date_debut.slice(0, 10) === e.date_fin.slice(0, 10);
  });

  constructor() {
    const location = inject(Location);
    effect(() => {
      const brut = this.id() ?? location.path().split('/').pop() ?? '';
      const num = Number(brut.split(/[?#]/)[0]);
      this.charger(num);
    });

    // Parallaxe légère du fond, désactivée si l'utilisateur réduit les animations
    afterNextRender(() => {
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      let cadre = 0;
      const surDefilement = () => {
        cancelAnimationFrame(cadre);
        cadre = requestAnimationFrame(() => {
          const el = this.fond()?.nativeElement;
          if (el) el.style.transform = `translate3d(0, ${Math.min(window.scrollY, 900) * 0.28}px, 0) scale(1.08)`;
        });
      };
      window.addEventListener('scroll', surDefilement, { passive: true });
      this.destroyRef.onDestroy(() => {
        window.removeEventListener('scroll', surDefilement);
        cancelAnimationFrame(cadre);
      });
    });
  }

  private charger(id: number): void {
    this.chargement.set(true);
    this.introuvable.set(false);
    if (!Number.isInteger(id) || id < 1) {
      this.chargement.set(false);
      this.introuvable.set(true);
      this.titre.setTitle('Événement introuvable · Liberté Center');
      return;
    }
    this.service.obtenir(id).subscribe({
      next: (e) => {
        this.evenement.set(e);
        this.chargement.set(false);
        this.titre.setTitle(`${e.titre} · Liberté Center`);
      },
      error: () => {
        this.evenement.set(null);
        this.introuvable.set(true);
        this.chargement.set(false);
        this.titre.setTitle('Événement introuvable · Liberté Center');
      },
    });
  }

  recharger(): void {
    const e = this.evenement();
    if (e) this.service.obtenir(e.id_evenement).subscribe((maj) => this.evenement.set(maj));
  }

  async copierLien(): Promise<void> {
    try {
      await navigator.clipboard.writeText(location.href);
      this.notifications.succes('Lien copié');
    } catch {
      this.notifications.erreur('Impossible de copier le lien');
    }
  }
}
