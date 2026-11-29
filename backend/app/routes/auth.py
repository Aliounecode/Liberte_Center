"""
Routes d'authentification.
Inscription des clients, connexion (login), récupération du profil courant.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.modeles.utilisateur import Utilisateur
from app.securite import (
    hacher_mot_de_passe,
    verifier_mot_de_passe,
    creer_jeton_acces,
    utilisateur_courant,
)
from app.schemas.utilisateur import (
    InscriptionClient,
    UtilisateurReponse,
    JetonReponse,
)

router = APIRouter(prefix="/auth", tags=["Authentification"])


def _jeton_pour(utilisateur: Utilisateur) -> JetonReponse:
    jeton = creer_jeton_acces({"sub": str(utilisateur.id_utilisateur), "role": utilisateur.role})
    return JetonReponse(
        access_token=jeton, utilisateur=UtilisateurReponse.model_validate(utilisateur)
    )


@router.post("/inscription", response_model=JetonReponse, status_code=status.HTTP_201_CREATED)
def inscription(donnees: InscriptionClient, session: Session = Depends(obtenir_session)):
    """
    Inscription d'un nouveau client.
    Le rôle est forcément 'client' (les autres rôles sont créés par un admin).
    """
    existant = session.scalar(select(Utilisateur.id_utilisateur).where(Utilisateur.email == donnees.email))
    if existant is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet email est déjà utilisé")

    utilisateur = Utilisateur(
        nom=donnees.nom,
        prenom=donnees.prenom,
        email=donnees.email,
        mot_de_passe=hacher_mot_de_passe(donnees.mot_de_passe),
        telephone=donnees.telephone,
        role="client",
    )
    session.add(utilisateur)
    session.commit()
    session.refresh(utilisateur)
    return _jeton_pour(utilisateur)


@router.post("/login", response_model=JetonReponse)
def login(
    identifiants: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(obtenir_session),
):
    """
    Connexion. Retourne un jeton JWT.
    Compatible OAuth2 : le champ 'username' correspond à l'email.
    """
    utilisateur = session.scalar(select(Utilisateur).where(Utilisateur.email == identifiants.username))

    if utilisateur is None or not verifier_mot_de_passe(identifiants.password, utilisateur.mot_de_passe):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not utilisateur.actif:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Ce compte est désactivé")

    utilisateur.derniere_connexion = datetime.now()
    session.commit()
    return _jeton_pour(utilisateur)


@router.get("/moi", response_model=UtilisateurReponse)
def profil_courant(utilisateur: Utilisateur = Depends(utilisateur_courant)):
    """Retourne les informations de l'utilisateur connecté."""
    return utilisateur
