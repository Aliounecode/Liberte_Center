import { Component, signal, OnInit } from '@angular/core';
import { DatePipe } from '@angular/common';
import { Icone } from '../../../shared/icone/icone';
import { LogsService, Log } from '../../../core/services/logs';

@Component({
  selector: 'app-admin-logs',
  standalone: true,
  imports: [DatePipe, Icone],
  templateUrl: './logs.html',
})
export class AdminLogs implements OnInit {
  logs = signal<Log[]>([]);
  chargement = signal(true);
  erreur = signal<string | null>(null);

  constructor(private logsService: LogsService) {}

  ngOnInit() {
    this.logsService.lister({ limite: 200 }).subscribe({
      next: (data) => {
        this.logs.set(data);
        this.chargement.set(false);
      },
      error: () => {
        this.erreur.set('Impossible de charger le journal.');
        this.chargement.set(false);
      },
    });
  }

  icone(action: string): string {
    if (action.includes('creation')) return 'plus';
    if (action.includes('modification')) return 'crayon';
    if (action.includes('desactivation')) return 'fermer';
    if (action.includes('activation')) return 'check';
    return 'journal';
  }
}
