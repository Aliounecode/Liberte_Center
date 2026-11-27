import { Component, signal, computed, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { UtilisateursService, CreationUtilisateur } from '../../../core/services/utilisateurs';
import { Utilisateur } from '../../../core/models/utilisateur';

@Component({
  selector: 'app-admin-utilisateurs',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './utilisateurs.html',
  styleUrl: './utilisateurs.css',
})
export class AdminUtilisateurs implements OnInit {
  utilisateurs = signal<Utilisateur[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);
  filtreRole = signal<string>('tous');

  modaleOuverte = signal(false);
  envoi = signal(false);
  erreurModale = signal<string | null>(null);

  // Modale détails
  modaleDetails = signal(false);
  details = signal<any | null>(null);

  // Modale édition
  modaleEdition = signal(false);
  idEdition = signal<number | null>(null);
  fEdit = {
    nom: '',
    prenom: '',
    email: '',
    telephone: '',
    role: 'client' as CreationUtilisateur['role'],
  };

  f = {
    nom: '',
    prenom: '',
    email: '',
    telephone: '',
    mot_de_passe: '',
    role: 'gestionnaire' as CreationUtilisateur['role'],
  };

  filtres = computed(() => {
    const r = this.filtreRole();
    if (r === 'tous') return this.utilisateurs();
    return this.utilisateurs().filter((u) => u.role === r);
  });

  constructor(private utilisateursService: UtilisateursService) {}

  ngOnInit() {
    this.charger();
  }

  charger() {
    this.chargement.set(true);
    this.utilisateursService.lister().subscribe({
      next: (data) => {
        this.utilisateurs.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger les utilisateurs.');
        this.chargement.set(false);
      },
    });
  }

  ouvrirCreation() {
    this.f = {
      nom: '',
      prenom: '',
      email: '',
      telephone: '',
      mot_de_passe: '',
      role: 'gestionnaire',
    };
    this.erreurModale.set(null);
    this.modaleOuverte.set(true);
  }
  fermerModale() {
    this.modaleOuverte.set(false);
  }

  creer() {
    if (!this.f.nom || !this.f.prenom || !this.f.email || !this.f.mot_de_passe) {
      this.erreurModale.set('Tous les champs sont obligatoires (sauf téléphone).');
      return;
    }
    this.envoi.set(true);
    this.erreurModale.set(null);
    this.utilisateursService
      .creer({
        nom: this.f.nom,
        prenom: this.f.prenom,
        email: this.f.email,
        telephone: this.f.telephone || null,
        mot_de_passe: this.f.mot_de_passe,
        role: this.f.role,
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.charger();
          this.fermerModale();
        },
        error: (err) => {
          this.envoi.set(false);
          this.erreurModale.set(err?.error?.detail ?? 'Erreur.');
        },
      });
  }

  basculerStatut(u: Utilisateur) {
    this.utilisateursService.changerStatut(u.id_utilisateur, !u.actif).subscribe({
      next: () => this.charger(),
      error: (err) => this.erreur.set(err?.error?.detail ?? 'Erreur.'),
    });
  }
  ouvrirDetails(u: Utilisateur) {
    this.modaleDetails.set(true);
    this.details.set(null);
    this.utilisateursService.obtenir(u.id_utilisateur).subscribe({
      next: (d) => this.details.set(d),
      error: () => this.erreur.set('Impossible de charger les détails.'),
    });
  }
  fermerDetails() {
    this.modaleDetails.set(false);
  }

  ouvrirEdition(u: Utilisateur) {
    this.idEdition.set(u.id_utilisateur);
    this.fEdit = {
      nom: u.nom,
      prenom: u.prenom,
      email: u.email,
      telephone: u.telephone ?? '',
      role: u.role,
    };
    this.erreurModale.set(null);
    this.modaleEdition.set(true);
  }
  fermerEdition() {
    this.modaleEdition.set(false);
  }

  enregistrerEdition() {
    const id = this.idEdition();
    if (!id) return;
    this.envoi.set(true);
    this.erreurModale.set(null);
    this.utilisateursService
      .modifier(id, {
        nom: this.fEdit.nom,
        prenom: this.fEdit.prenom,
        email: this.fEdit.email,
        telephone: this.fEdit.telephone || null,
        role: this.fEdit.role,
      })
      .subscribe({
        next: () => {
          this.envoi.set(false);
          this.charger();
          this.fermerEdition();
        },
        error: (err) => {
          this.envoi.set(false);
          this.erreurModale.set(err?.error?.detail ?? 'Erreur.');
        },
      });
  }

  supprimer(u: Utilisateur) {
    const ok = confirm(
      `Supprimer définitivement ${u.prenom} ${u.nom} ?\n\n` +
        `Si ce compte a un historique, la suppression sera refusée (désactivez-le à la place).`,
    );
    if (!ok) return;
    this.utilisateursService.supprimer(u.id_utilisateur).subscribe({
      next: () => this.charger(),
      error: (err) => this.erreur.set(err?.error?.detail ?? 'Impossible de supprimer.'),
    });
  }

  libelleRole(r: string): string {
    const map: Record<string, string> = {
      client: 'Client',
      gestionnaire: 'Gestionnaire',
      vendeur: 'Vendeur',
      admin: 'Admin',
    };
    return map[r] ?? r;
  }
}
