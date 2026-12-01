import { Routes } from '@angular/router';
import { PageEvenement } from './pages/evenement/evenement';
import { Connexion } from './pages/auth/connexion/connexion';
import { LayoutClient } from './shared/layout-client/layout-client';
import { Espaces } from './pages/client/espaces/espaces';
import { Reserver } from './pages/client/reserver/reserver';
import { MesReservations } from './pages/client/mes-reservations/mes-reservations';
import { LayoutGestion } from './shared/layout-gestion/layout-gestion';
import { Dashboard } from './pages/gestion/dashboard/dashboard';
import { authGuard } from './core/guards/auth-guard';
import { roleGuard } from './core/guards/role-guard';
import { GestionReservations } from './pages/gestion/reservations/reservations';
import { GestionPaiements } from './pages/gestion/paiements/paiements';
import { GestionEspaces } from './pages/gestion/espaces/espaces';
import { LayoutVendeur } from './shared/layout-vendeur/layout-vendeur';
import { Pos } from './pages/restaurant/pos/pos';
import { RestaurantCommandes } from './pages/restaurant/commandes/commandes';
import { RestaurantMenu } from './pages/restaurant/menu/menu';
import { LayoutAdmin } from './shared/layout-admin/layout-admin';
import { AdminUtilisateurs } from './pages/admin/utilisateurs/utilisateurs';
import { AdminLogs } from './pages/admin/logs/logs';
import { Landing } from './pages/landing/landing';
import { GestionStatistiques } from './pages/gestion/statistiques/statistiques';
import { Fidelite } from './pages/client/fidelite/fidelite';
import { GestionFidelite } from './pages/gestion/fidelite/fidelite';
import { GestionActiviteJour } from './pages/gestion/activite-jour/activite-jour';
import { EvenementsClient } from './pages/client/evenements/evenements';
import { GestionEvenements } from './pages/gestion/evenements/evenements';
import { GestionDemandesEvenements } from './pages/gestion/demandes-evenements/demandes-evenements';

export const routes: Routes = [
  // Page d'accueil publique (landing)
  { path: '', component: Landing },

  { path: 'evenements/:id', component: PageEvenement },

  { path: 'connexion', component: Connexion },

  // Espace client (déplacé sur /app)
  {
    path: 'app',
    component: LayoutClient,
    canActivate: [authGuard],
    children: [
      { path: 'espaces', component: Espaces },
      { path: 'reserver/:id', component: Reserver },
      { path: 'mes-reservations', component: MesReservations },
      { path: 'evenements', component: EvenementsClient },
      { path: 'fidelite', component: Fidelite },
      { path: '', redirectTo: 'espaces', pathMatch: 'full' },
    ],
  },

  // Espace gestionnaire (protégé par rôle)
  {
    path: 'gestion',
    component: LayoutGestion,
    canActivate: [authGuard, roleGuard(['gestionnaire', 'admin'])],
    children: [
      { path: 'dashboard', component: Dashboard },
      { path: 'reservations', component: GestionReservations },
      { path: 'paiements', component: GestionPaiements },
      { path: 'statistiques', component: GestionStatistiques },
      { path: 'fidelite', component: GestionFidelite },
      { path: 'espaces', component: GestionEspaces },
      { path: 'evenements', component: GestionEvenements },
      { path: 'demandes-evenements', component: GestionDemandesEvenements },
      { path: 'activite-jour', component: GestionActiviteJour },
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
    ],
  },

  {
    path: 'restaurant',
    component: LayoutVendeur,
    canActivate: [authGuard, roleGuard(['vendeur', 'admin'])],
    children: [
      { path: 'pos', component: Pos },
      { path: 'commandes', component: RestaurantCommandes },
      { path: 'menu', component: RestaurantMenu },
      { path: '', redirectTo: 'pos', pathMatch: 'full' },
    ],
  },

  {
    path: 'admin',
    component: LayoutAdmin,
    canActivate: [authGuard, roleGuard(['admin'])],
    children: [
      { path: 'utilisateurs', component: AdminUtilisateurs },
      { path: 'logs', component: AdminLogs },
      { path: '', redirectTo: 'utilisateurs', pathMatch: 'full' },
    ],
  },

  { path: '**', redirectTo: '' },
];
