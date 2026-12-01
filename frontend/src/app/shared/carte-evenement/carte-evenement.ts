import { DatePipe, DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, input, output } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Evenement, libelleTypeEvenement } from '../../core/models/evenement';
import { Icone } from '../icone/icone';
import { Image } from '../image/image';
import { Motif } from '../motif/motif';

/** Carte d'un événement publié par Liberté Center (landing page et espace client). */
@Component({
  selector: 'app-carte-evenement',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [DatePipe, DecimalPipe, RouterLink, Icone, Image, Motif],
  templateUrl: './carte-evenement.html',
  styleUrl: './carte-evenement.css',
})
export class CarteEvenement {
  evenement = input.required<Evenement>();
  participer = output<Evenement>();

  libelleType = computed(() => libelleTypeEvenement(this.evenement().type));
  termine = computed(() => this.evenement().statut === 'terminee');
  libelleStatut = computed(
    () => ({ en_cours: 'En cours', a_venir: 'À venir', terminee: 'Terminée' })[this.evenement().statut],
  );
  tonStatut = computed(() => ({ en_cours: 'succes', a_venir: 'info', terminee: '' })[this.evenement().statut]);
  complet = computed(() => this.evenement().places_restantes === 0);
  inscriptionPossible = computed(
    () => !this.termine() && this.evenement().inscription_ouverte && !this.complet(),
  );
}
