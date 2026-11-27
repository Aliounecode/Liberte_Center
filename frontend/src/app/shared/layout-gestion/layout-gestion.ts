import { Component } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive, Router } from '@angular/router';
import { AuthService } from '../../core/services/auth';
import { DateJour } from '../date-jour/date-jour';

@Component({
  selector: 'app-layout-gestion',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, DateJour],
  templateUrl: './layout-gestion.html',
  styleUrl: './layout-gestion.css',
})
export class LayoutGestion {
  constructor(
    public auth: AuthService,
    private router: Router,
  ) {}

  deconnexion() {
    this.auth.deconnexion();
    this.router.navigate(['/connexion']);
  }
}
