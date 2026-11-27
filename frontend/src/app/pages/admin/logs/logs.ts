import { Component, signal, OnInit } from '@angular/core';
import { DatePipe } from '@angular/common';
import { LogsService, Log } from '../../../core/services/logs';

@Component({
  selector: 'app-admin-logs',
  standalone: true,
  imports: [DatePipe],
  templateUrl: './logs.html',
  styleUrl: './logs.css',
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
    if (action.includes('creation')) return '➕';
    if (action.includes('modification')) return '✏️';
    if (action.includes('desactivation')) return '🔒';
    if (action.includes('activation')) return '🔓';
    return '•';
  }
}
