import { Component } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive, Router } from '@angular/router';
import { AuthService } from '../../core/services/auth';
import { DateJour } from '../date-jour/date-jour';

@Component({
  selector: 'app-layout-admin',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, DateJour],
  templateUrl: './layout-admin.html',
  styleUrl: './layout-admin.css',
})
export class LayoutAdmin {
  constructor(
    public auth: AuthService,
    private router: Router,
  ) {}
  deconnexion() {
    this.auth.deconnexion();
    this.router.navigate(['/connexion']);
  }
}
