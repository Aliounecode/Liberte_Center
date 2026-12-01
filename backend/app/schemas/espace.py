"""
Schémas Pydantic pour les espaces de coworking.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict, computed_field

from app.tarification import prix_ttc, TAUX_TVA


# --- Entrée : création d'un espace ---
class EspaceCreation(BaseModel):
    nom: str = Field(..., min_length=2, max_length=100)
    type: str = Field(..., min_length=2, max_length=50)
    capacite: int = Field(..., gt=0)
    prix_jour: float = Field(..., ge=0)
    prix_demi_journee: Optional[float] = Field(None, ge=0)
    prix_mois: Optional[float] = Field(None, ge=0)
    description: Optional[str] = None
    equipements: Optional[str] = None
    disponible: bool = True
    photo_url: Optional[str] = Field(None, max_length=500)


# --- Entrée : modification d'un espace (tous les champs optionnels) ---
class EspaceModification(BaseModel):
    nom: Optional[str] = Field(None, min_length=2, max_length=100)
    type: Optional[str] = Field(None, min_length=2, max_length=50)
    capacite: Optional[int] = Field(None, gt=0)
    prix_jour: Optional[float] = Field(None, ge=0)
    prix_demi_journee: Optional[float] = Field(None, ge=0)
    prix_mois: Optional[float] = Field(None, ge=0)
    description: Optional[str] = None
    equipements: Optional[str] = None
    disponible: Optional[bool] = None
    photo_url: Optional[str] = Field(None, max_length=500)


# --- Sortie : espace complet ---
class EspaceReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_espace: int
    nom: str
    type: str
    capacite: int
    prix_jour: float
    prix_demi_journee: Optional[float] = None
    prix_mois: Optional[float] = None
    description: Optional[str] = None
    equipements: Optional[str] = None
    disponible: bool
    photo_url: Optional[str] = None
    date_creation: Optional[datetime] = None

    # Les prix ci-dessus sont HORS TAXES ; le TTC (TVA 18 %) est calculé.
    @computed_field
    @property
    def prix_jour_ttc(self) -> float:
        return prix_ttc(self.prix_jour)

    @computed_field
    @property
    def prix_demi_journee_ttc(self) -> Optional[float]:
        return prix_ttc(self.prix_demi_journee)

    @computed_field
    @property
    def prix_mois_ttc(self) -> Optional[float]:
        return prix_ttc(self.prix_mois)

    @computed_field
    @property
    def taux_tva(self) -> float:
        return float(TAUX_TVA)
