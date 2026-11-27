import { Component } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive, Router } from '@angular/router';
import { AuthService } from '../../core/services/auth';
import { DateJour } from '../date-jour/date-jour';

@Component({
  selector: 'app-layout-client',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, DateJour],
  templateUrl: './layout-client.html',
  styleUrl: './layout-client.css',
})
export class LayoutClient {
  constructor(
    public auth: AuthService,
    private router: Router,
  ) {}

  deconnexion() {
    this.auth.deconnexion();
    this.router.navigate(['/connexion']);
  }
}
