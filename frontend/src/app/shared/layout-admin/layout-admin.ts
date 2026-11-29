import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { GroupeNav, ShellPersonnel } from '../shell-personnel/shell-personnel';

@Component({
  selector: 'app-layout-admin',
  standalone: true,
  imports: [RouterOutlet, ShellPersonnel],
  templateUrl: './layout-admin.html',
})
export class LayoutAdmin {
  groupes: GroupeNav[] = [
    {
      titre: 'Système',
      liens: [
        { chemin: '/admin/utilisateurs', libelle: 'Utilisateurs', icone: 'utilisateurs' },
        { chemin: '/admin/logs', libelle: "Journal d'audit", icone: 'journal' },
      ],
    },
  ];
}
