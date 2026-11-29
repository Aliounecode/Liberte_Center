import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { ThemeService } from './core/services/theme';
import { Notifications } from './shared/notifications/notifications';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, Notifications],
  templateUrl: './app.html',
})
export class App {
  // Instancié au démarrage pour appliquer le thème dès le premier rendu
  private theme = inject(ThemeService);
}
