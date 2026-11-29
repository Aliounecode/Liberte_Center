import { Component, signal, OnInit } from '@angular/core';
import { EspacesService } from '../../../core/services/espaces';
import { Espace } from '../../../core/models/espace';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { Icone } from '../../../shared/icone/icone';
import { Image } from '../../../shared/image/image';
import { Motif } from '../../../shared/motif/motif';

@Component({
  selector: 'app-espaces',
  standalone: true,
  imports: [DecimalPipe, RouterLink, Icone, Image, Motif],
  templateUrl: './espaces.html',
  styleUrl: './espaces.css',
})
export class Espaces implements OnInit {
  espaces = signal<Espace[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  constructor(private espacesService: EspacesService) {}

  ngOnInit() {
    this.espacesService.lister().subscribe({
      next: (data) => {
        this.espaces.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger les espaces.');
        this.chargement.set(false);
      },
    });
  }

}
