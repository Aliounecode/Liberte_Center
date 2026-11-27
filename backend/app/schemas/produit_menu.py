"""
Schémas Pydantic pour les produits du menu (restaurant Café L'Envol).
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


# --- Entrée : création d'un produit ---
class ProduitCreation(BaseModel):
    nom: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    prix: float = Field(..., ge=0)
    categorie: str = Field(..., min_length=2, max_length=50)
    disponible: bool = True
    photo_url: Optional[str] = Field(None, max_length=500)
    stock_actuel: Optional[int] = Field(None, ge=0)
    seuil_alerte: Optional[int] = Field(None, ge=0)


# --- Entrée : modification (tous champs optionnels) ---
class ProduitModification(BaseModel):
    nom: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = None
    prix: Optional[float] = Field(None, ge=0)
    categorie: Optional[str] = Field(None, min_length=2, max_length=50)
    disponible: Optional[bool] = None
    photo_url: Optional[str] = Field(None, max_length=500)
    stock_actuel: Optional[int] = Field(None, ge=0)
    seuil_alerte: Optional[int] = Field(None, ge=0)


# --- Sortie : produit complet ---
class ProduitReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_produit: int
    nom: str
    description: Optional[str] = None
    prix: float
    categorie: str
    disponible: bool
    photo_url: Optional[str] = None
    date_creation: Optional[datetime] = None
    stock_actuel: int = 0
    seuil_alerte: int = 5