import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_URL } from './api.config';

export interface Produit {
  id_produit: number;
  nom: string;
  description?: string | null;
  prix: number;
  categorie: string;
  disponible: boolean;
  stock_actuel: number;
  seuil_alerte: number;
  photo_url?: string | null;
}

@Injectable({ providedIn: 'root' })
export class ProduitsService {
  constructor(private http: HttpClient) {}

  lister(filtres?: { categorie?: string; disponible?: boolean }): Observable<Produit[]> {
    let params = new HttpParams();
    if (filtres?.categorie) params = params.set('categorie', filtres.categorie);
    if (filtres?.disponible !== undefined)
      params = params.set('disponible', String(filtres.disponible));
    return this.http.get<Produit[]>(`${API_URL}/produits`, { params });
  }

  categories(): Observable<string[]> {
    return this.http.get<string[]>(`${API_URL}/produits/categories`);
  }

  creer(donnees: Partial<Produit>): Observable<Produit> {
    return this.http.post<Produit>(`${API_URL}/produits`, donnees);
  }

  modifier(id: number, donnees: Partial<Produit>): Observable<Produit> {
    return this.http.put<Produit>(`${API_URL}/produits/${id}`, donnees);
  }

  supprimer(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/produits/${id}`);
  }
  reapprovisionner(id: number, quantite: number): Observable<Produit> {
    return this.http.put<Produit>(
      `${API_URL}/produits/${id}/reapprovisionner?quantite=${quantite}`,
      {},
    );
  }

  /** Téléverse (ou remplace) la photo sur Cloudinary via le backend. */
  televerserPhoto(id: number, fichier: File): Observable<Produit> {
    const form = new FormData();
    form.append('fichier', fichier);
    return this.http.post<Produit>(`${API_URL}/produits/${id}/photo`, form);
  }

  retirerPhoto(id: number): Observable<Produit> {
    return this.http.delete<Produit>(`${API_URL}/produits/${id}/photo`);
  }
}
