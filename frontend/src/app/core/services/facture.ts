import { Injectable } from '@angular/core';
import { Reservation } from '../models/reservation';
import { EtatFinancier } from './paiements';
import { libelleCreneau } from '../utils/tarification';

@Injectable({ providedIn: 'root' })
export class FactureService {
  private nomClient(r: Reservation): string {
    if (r.client_nom) return r.client_nom;
    if (r.client_compte_nom) return r.client_compte_nom;
    return 'Client #' + r.id_client;
  }

  private libelleType(type: string): string {
    const map: Record<string, string> = {
      demi_journee: 'Demi-journée',
      journee: 'Journée',
      mois: 'Mensuel',
    };
    return map[type] ?? type;
  }

  private libelleMode(mode: string): string {
    const map: Record<string, string> = {
      wave: 'Wave',
      orange_money: 'Orange Money',
      free_money: 'Free Money',
      especes: 'Espèces',
      virement: 'Virement',
    };
    return map[mode] ?? mode;
  }

  private formatMontant(n: number): string {
    // Espaces fines insécables remplacées : la police du PDF ne les rend pas
    return new Intl.NumberFormat('fr-FR').format(n).replace(/[\u202f\u00a0]/g, ' ') + ' FCFA';
  }

  private formatDate(d?: string | null): string {
    if (!d) return '—';
    return new Date(d).toLocaleDateString('fr-FR', {
      day: '2-digit',
      month: 'long',
      year: 'numeric',
    });
  }

  async genererFacture(reservation: Reservation, etat: EtatFinancier): Promise<void> {
    // Import dynamique : jsPDF (lourd) n'est chargé qu'au premier téléchargement
    const { default: jsPDF } = await import('jspdf');
    const doc = new jsPDF();
    const pageW = doc.internal.pageSize.getWidth();
    const marge = 20;

    // Couleurs du thème (RGB)
    const ink: [number, number, number] = [26, 23, 20];
    const terracotta: [number, number, number] = [199, 92, 51];
    const inkSoft: [number, number, number] = [74, 68, 61];

    let y = 24;

    // --- En-tête ---
    doc.setFontSize(22);
    doc.setTextColor(...ink);
    doc.setFont('helvetica', 'bold');
    doc.text('Liberté Center', marge, y);

    doc.setFontSize(9);
    doc.setTextColor(...inkSoft);
    doc.setFont('helvetica', 'normal');
    doc.text('Espace de coworking — Liberté 5, Dakar', marge, y + 6);

    // Bloc "FACTURE" à droite
    doc.setFontSize(20);
    doc.setTextColor(...terracotta);
    doc.setFont('helvetica', 'bold');
    doc.text('FACTURE', pageW - marge, y, { align: 'right' });

    doc.setFontSize(9);
    doc.setTextColor(...inkSoft);
    doc.setFont('helvetica', 'normal');
    doc.text('N° ' + String(reservation.id_reservation).padStart(5, '0'), pageW - marge, y + 6, {
      align: 'right',
    });
    doc.text('Date : ' + this.formatDate(new Date().toISOString()), pageW - marge, y + 11, {
      align: 'right',
    });

    // Ligne de séparation
    y += 22;
    doc.setDrawColor(220, 215, 205);
    doc.line(marge, y, pageW - marge, y);

    // --- Infos client ---
    y += 12;
    doc.setFontSize(10);
    doc.setTextColor(...inkSoft);
    doc.setFont('helvetica', 'bold');
    doc.text('FACTURÉ À', marge, y);

    y += 6;
    doc.setFontSize(12);
    doc.setTextColor(...ink);
    doc.text(this.nomClient(reservation), marge, y);

    if (reservation.client_telephone) {
      y += 5;
      doc.setFontSize(9);
      doc.setTextColor(...inkSoft);
      doc.setFont('helvetica', 'normal');
      doc.text('Tél : ' + reservation.client_telephone, marge, y);
    }

    // --- Tableau de prestation ---
    y += 16;
    // En-tête du tableau
    doc.setFillColor(...ink);
    doc.rect(marge, y, pageW - marge * 2, 9, 'F');
    doc.setTextColor(255, 255, 255);
    doc.setFontSize(9);
    doc.setFont('helvetica', 'bold');
    doc.text('PRESTATION', marge + 4, y + 6);
    doc.text('PÉRIODE', marge + 90, y + 6);
    doc.text('MONTANT HT', pageW - marge - 4, y + 6, { align: 'right' });

    // Ligne de prestation
    y += 9;
    doc.setFillColor(251, 248, 241);
    doc.rect(marge, y, pageW - marge * 2, 16, 'F');
    doc.setTextColor(...ink);
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(10);

    const espacesNoms = reservation.espaces.map((e) => e.nom).join(', ');
    const presta = `${espacesNoms}\n${libelleCreneau(reservation.type_location, reservation.creneau, reservation.heure_debut, reservation.heure_fin)}`;
    doc.text(doc.splitTextToSize(presta, 80), marge + 4, y + 6);

    const periode = `${this.formatDate(reservation.date_debut)}\nau ${this.formatDate(reservation.date_fin)}`;
    doc.setFontSize(8);
    doc.text(periode, marge + 90, y + 5);

    doc.setFontSize(10);
    doc.text(this.formatMontant(reservation.montant_ht), pageW - marge - 4, y + 6, {
      align: 'right',
    });

    // --- Récap paiements ---
    y += 26;
    doc.setDrawColor(220, 215, 205);
    doc.line(pageW - marge - 80, y, pageW - marge, y);

    y += 8;
    doc.setFontSize(10);
    doc.setTextColor(...inkSoft);
    doc.setFont('helvetica', 'normal');
    doc.text('Total HT', pageW - marge - 80, y);
    doc.setTextColor(...ink);
    doc.text(this.formatMontant(reservation.montant_ht), pageW - marge - 4, y, { align: 'right' });

    y += 7;
    doc.setTextColor(...inkSoft);
    doc.text('TVA (18 %)', pageW - marge - 80, y);
    doc.setTextColor(...ink);
    doc.text(this.formatMontant(reservation.montant_tva), pageW - marge - 4, y, { align: 'right' });

    y += 7;
    doc.setFont('helvetica', 'bold');
    doc.setTextColor(...inkSoft);
    doc.text('Total TTC', pageW - marge - 80, y);
    doc.setTextColor(...ink);
    doc.text(this.formatMontant(etat.montant_total), pageW - marge - 4, y, { align: 'right' });
    doc.setFont('helvetica', 'normal');

    y += 7;
    doc.setTextColor(...inkSoft);
    doc.text('Payé', pageW - marge - 80, y);
    doc.setTextColor(...ink);
    doc.text(this.formatMontant(etat.montant_paye), pageW - marge - 4, y, { align: 'right' });

    y += 9;
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(12);
    doc.setTextColor(...terracotta);
    doc.text('Reste à payer', pageW - marge - 80, y);
    doc.text(this.formatMontant(etat.montant_restant), pageW - marge - 4, y, { align: 'right' });

    // --- Détail des paiements ---
    if (etat.paiements && etat.paiements.length > 0) {
      y += 16;
      doc.setFontSize(9);
      doc.setTextColor(...inkSoft);
      doc.setFont('helvetica', 'bold');
      doc.text('DÉTAIL DES PAIEMENTS', marge, y);
      y += 6;
      doc.setFont('helvetica', 'normal');
      doc.setTextColor(...ink);
      etat.paiements.forEach((p) => {
        const ligne = `${this.formatDate(p.date_paiement)} — ${this.libelleMode(p.mode_paiement)} (${p.type_paiement}) : ${this.formatMontant(p.montant)}`;
        doc.text(ligne, marge + 2, y);
        y += 5.5;
      });
    }

    // --- Pied de page ---
    const pageH = doc.internal.pageSize.getHeight();
    doc.setDrawColor(220, 215, 205);
    doc.line(marge, pageH - 24, pageW - marge, pageH - 24);
    doc.setFontSize(8);
    doc.setTextColor(...inkSoft);
    doc.setFont('helvetica', 'italic');
    doc.text('Merci de votre confiance — Liberté Center Hub', pageW / 2, pageH - 16, {
      align: 'center',
    });

    // Télécharger
    doc.save(`facture-LC-${String(reservation.id_reservation).padStart(5, '0')}.pdf`);
  }
}
