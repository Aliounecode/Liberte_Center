import { ChangeDetectionStrategy, Component, HostListener, inject } from '@angular/core';
import { NotificationsService } from '../../core/services/notifications';
import { Icone } from '../icone/icone';

/** Hôte global : affiche les toasts et la boîte de confirmation. Placé une fois dans app.html. */
@Component({
  selector: 'app-notifications',
  standalone: true,
  imports: [Icone],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './notifications.html',
  styleUrl: './notifications.css',
})
export class Notifications {
  service = inject(NotificationsService);

  @HostListener('document:keydown.escape')
  echap(): void {
    this.service.confirmation()?.resoudre(false);
  }

  icone(type: string): string {
    return type === 'succes' ? 'check' : type === 'erreur' ? 'alerte' : 'info';
  }
}
