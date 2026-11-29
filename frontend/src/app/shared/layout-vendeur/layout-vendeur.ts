import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { GroupeNav, ShellPersonnel } from '../shell-personnel/shell-personnel';

@Component({
  selector: 'app-layout-vendeur',
  standalone: true,
  imports: [RouterOutlet, ShellPersonnel],
  templateUrl: './layout-vendeur.html',
})
export class LayoutVendeur {
  groupes: GroupeNav[] = [
    {
      liens: [
        { chemin: '/restaurant/pos', libelle: 'Point de vente', icone: 'panier' },
        { chemin: '/restaurant/commandes', libelle: 'Commandes', icone: 'liste' },
        { chemin: '/restaurant/menu', libelle: 'Menu et stocks', icone: 'couverts' },
      ],
    },
  ];
}
