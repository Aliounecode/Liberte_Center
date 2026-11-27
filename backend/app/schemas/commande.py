"""
Schémas Pydantic pour les commandes du restaurant Café L'Envol.
"""
from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field, ConfigDict


# --- Entrée : une ligne de commande ---
class LigneCommande(BaseModel):
    id_produit: int
    quantite: int = Field(..., gt=0)


# --- Entrée : création d'une commande ---
class CommandeCreation(BaseModel):
    id_client: Optional[int] = Field(None, description="Optionnel : client de passage non enregistré")
    lignes: list[LigneCommande] = Field(..., min_length=1)
    mode_paiement: Optional[Literal["wave", "orange_money", "free_money", "especes", "virement"]] = None
    notes: Optional[str] = None
    client_nom: Optional[str] = Field(None, max_length=150)


# --- Entrée : changement de statut ---
class CommandeStatut(BaseModel):
    statut: Literal["en_preparation", "prete", "servie", "annulee"]


# --- Sortie : ligne détaillée ---
class LigneCommandeReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_produit: int
    nom_produit: str
    quantite: int
    prix_unitaire: float
    sous_total: float


# --- Sortie : commande complète ---
class CommandeReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_commande: int
    id_client: Optional[int] = None
    id_vendeur: int
    date_commande: Optional[datetime] = None
    montant_total: float
    statut: str
    mode_paiement: Optional[str] = None
    notes: Optional[str] = None
    lignes: list[LigneCommandeReponse] = []
    client_nom: Optional[str] = None
    vendeur_nom: Optional[str] = None