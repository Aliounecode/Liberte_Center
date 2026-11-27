"""
Schémas Pydantic pour la validation des données utilisateur.
Séparent clairement ce qui entre (requêtes) de ce qui sort (réponses).
"""
from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, EmailStr, Field, ConfigDict


# --- Entrée : inscription d'un nouveau client ---
class InscriptionClient(BaseModel):
    nom: str = Field(..., min_length=2, max_length=100)
    prenom: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    mot_de_passe: str = Field(..., min_length=6, max_length=72)
    telephone: Optional[str] = Field(None, max_length=20)


# --- Entrée : création d'un utilisateur par un admin (avec choix du rôle) ---
class CreationUtilisateur(BaseModel):
    nom: str = Field(..., min_length=2, max_length=100)
    prenom: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    mot_de_passe: str = Field(..., min_length=6, max_length=72)
    telephone: Optional[str] = Field(None, max_length=20)
    role: Literal["client", "gestionnaire", "vendeur", "admin"]


# --- Entrée : connexion ---
class Connexion(BaseModel):
    email: EmailStr
    mot_de_passe: str


# --- Entrée : modification d'un utilisateur par un admin ---
class UtilisateurModification(BaseModel):
    nom: Optional[str] = Field(None, min_length=2, max_length=100)
    prenom: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    telephone: Optional[str] = Field(None, max_length=20)
    role: Optional[Literal["client", "gestionnaire", "vendeur", "admin"]] = None


# --- Sortie : utilisateur (jamais le mot de passe) ---
class UtilisateurReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_utilisateur: int
    nom: str
    prenom: str
    email: EmailStr
    telephone: Optional[str] = None
    role: str
    actif: bool
    date_inscription: Optional[datetime] = None


# --- Sortie : jeton d'accès après connexion ---
class JetonReponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    utilisateur: UtilisateurReponse