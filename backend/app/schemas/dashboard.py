"""
Schémas Pydantic pour le tableau de bord (KPIs et statistiques).
"""
from pydantic import BaseModel


# --- Vue d'ensemble (cartes KPI) ---
class StatistiquesGenerales(BaseModel):
    # Coworking
    total_espaces: int
    espaces_disponibles: int
    reservations_en_attente: int
    reservations_validees: int
    reservations_confirmees: int = 0
    paiements_a_verifier: int = 0
    revenus_reservations: float          # somme des paiements confirmés liés aux réservations

    # Restaurant
    commandes_du_jour: int
    revenus_restaurant_du_jour: float

    # Utilisateurs
    total_clients: int


# --- Répartition par statut (pour graphiques) ---
class RepartitionStatut(BaseModel):
    statut: str
    nombre: int


# --- Revenu par jour (pour graphique d'évolution) ---
class RevenuParJour(BaseModel):
    jour: str
    montant: float


# --- Top produit vendu ---
class TopProduit(BaseModel):
    nom: str
    quantite_vendue: int
    revenu: float