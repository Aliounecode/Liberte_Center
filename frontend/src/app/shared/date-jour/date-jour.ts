import { Component, signal } from '@angular/core';

@Component({
  selector: 'app-date-jour',
  standalone: true,
  imports: [],
  templateUrl: './date-jour.html',
  styleUrl: './date-jour.css',
})
export class DateJour {
  // Date du jour formatée en français
  dateFormatee = signal<string>(this.formater());

  private formater(): string {
    const maintenant = new Date();
    const texte = maintenant.toLocaleDateString('fr-FR', {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    });
    // Mettre la première lettre en majuscule (ex. "lundi" -> "Lundi")
    return texte.charAt(0).toUpperCase() + texte.slice(1);
  }
}
