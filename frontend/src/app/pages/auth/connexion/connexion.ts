import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../../core/services/auth';
import { Ciel } from '../../../shared/ciel/ciel';
import { Icone } from '../../../shared/icone/icone';
import { Logo } from '../../../shared/logo/logo';

@Component({
  selector: 'app-connexion',
  standalone: true,
  imports: [FormsModule, RouterLink, Ciel, Icone, Logo],
  templateUrl: './connexion.html',
  styleUrl: './connexion.css',
})
export class Connexion {
  mode = signal<'login' | 'register'>('login');
  chargement = signal(false);
  erreur = signal<string | null>(null);
  afficherMdp = signal(false);

  // Champs connexion
  loginEmail = '';
  loginMdp = '';

  // Champs inscription
  regNom = '';
  regPrenom = '';
  regEmail = '';
  regTel = '';
  regMdp = '';

  constructor(
    private auth: AuthService,
    private router: Router,
  ) {}

  basculer(mode: 'login' | 'register') {
    this.mode.set(mode);
    this.erreur.set(null);
  }

  toggleMdp() {
    this.afficherMdp.set(!this.afficherMdp());
  }

  seConnecter() {
    if (!this.loginEmail || !this.loginMdp) {
      this.erreur.set('Veuillez remplir tous les champs.');
      return;
    }
    this.chargement.set(true);
    this.erreur.set(null);

    this.auth.login(this.loginEmail, this.loginMdp).subscribe({
      next: () => {
        this.chargement.set(false);
        this.redirigerSelonRole();
      },
      error: (err) => {
        this.chargement.set(false);
        this.erreur.set(err?.error?.detail ?? 'Email ou mot de passe incorrect.');
      },
    });
  }

  sInscrire() {
    if (!this.regNom || !this.regPrenom || !this.regEmail || !this.regMdp) {
      this.erreur.set('Veuillez remplir tous les champs obligatoires.');
      return;
    }
    this.chargement.set(true);
    this.erreur.set(null);

    this.auth
      .inscription({
        nom: this.regNom,
        prenom: this.regPrenom,
        email: this.regEmail,
        telephone: this.regTel || null,
        mot_de_passe: this.regMdp,
      })
      .subscribe({
        next: () => {
          this.chargement.set(false);
          this.redirigerSelonRole();
        },
        error: (err) => {
          this.chargement.set(false);
          this.erreur.set(err?.error?.detail ?? "Erreur lors de l'inscription.");
        },
      });
  }

  private redirigerSelonRole() {
    const role = this.auth.role();
    switch (role) {
      case 'admin':
        this.router.navigate(['/admin']);
        break;
      case 'gestionnaire':
        this.router.navigate(['/gestion']);
        break;
      case 'vendeur':
        this.router.navigate(['/restaurant']);
        break;
      default:
        this.router.navigate(['/app/espaces']); // client
    }
  }
}
