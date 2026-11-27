"""
Sécurité : hachage des mots de passe (bcrypt) et gestion des jetons JWT.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.configuration import configuration
from app.base_de_donnees import obtenir_connexion


# --- Hachage des mots de passe (bcrypt directement, sans passlib) ---
def hacher_mot_de_passe(mot_de_passe: str) -> str:
    """Retourne le hash bcrypt d'un mot de passe en clair."""
    octets = mot_de_passe.encode("utf-8")
    # bcrypt limite à 72 octets : on tronque proprement si nécessaire
    octets = octets[:72]
    sel = bcrypt.gensalt()
    return bcrypt.hashpw(octets, sel).decode("utf-8")


def verifier_mot_de_passe(mot_de_passe_clair: str, mot_de_passe_hache: str) -> bool:
    """Vérifie qu'un mot de passe en clair correspond au hash stocké."""
    octets = mot_de_passe_clair.encode("utf-8")[:72]
    try:
        return bcrypt.checkpw(octets, mot_de_passe_hache.encode("utf-8"))
    except ValueError:
        return False


# --- Jetons JWT ---
def creer_jeton_acces(donnees: dict, duree: Optional[timedelta] = None) -> str:
    """
    Crée un jeton JWT signé.
    `donnees` doit contenir au minimum {"sub": <id_utilisateur>, "role": <role>}
    """
    a_encoder = donnees.copy()
    expiration = datetime.now(timezone.utc) + (
        duree or timedelta(minutes=configuration.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    a_encoder.update({"exp": expiration})
    return jwt.encode(a_encoder, configuration.SECRET_KEY, algorithm=configuration.ALGORITHM)


# --- Récupération de l'utilisateur courant ---
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

_exception_identifiants = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Identifiants invalides ou jeton expiré",
    headers={"WWW-Authenticate": "Bearer"},
)


def utilisateur_courant(
    jeton: str = Depends(oauth2_scheme),
    conn=Depends(obtenir_connexion),
) -> dict:
    """
    Dépendance FastAPI : décode le JWT, vérifie l'utilisateur en base
    et retourne ses informations (sans le mot de passe).
    """
    try:
        charge = jwt.decode(
            jeton, configuration.SECRET_KEY, algorithms=[configuration.ALGORITHM]
        )
        id_utilisateur = charge.get("sub")
        if id_utilisateur is None:
            raise _exception_identifiants
    except JWTError:
        raise _exception_identifiants

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id_utilisateur, nom, prenom, email, telephone, role, actif
            FROM utilisateurs
            WHERE id_utilisateur = %s
            """,
            (int(id_utilisateur),),
        )
        utilisateur = cur.fetchone()

    if utilisateur is None:
        raise _exception_identifiants
    if not utilisateur["actif"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte est désactivé",
        )

    return utilisateur


def exiger_roles(*roles_autorises: str):
    """
    Génère une dépendance qui vérifie que l'utilisateur courant
    possède l'un des rôles autorisés.

    Usage :
        @router.get("/admin", dependencies=[Depends(exiger_roles("admin"))])
    """
    def verificateur(utilisateur: dict = Depends(utilisateur_courant)) -> dict:
        if utilisateur["role"] not in roles_autorises:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous n'avez pas les droits nécessaires pour cette action",
            )
        return utilisateur

    return verificateur