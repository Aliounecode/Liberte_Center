"""
Routes de gestion des espaces de coworking.
Lecture : publique (les clients consultent le catalogue).
Création / modification / suppression / photo : gestionnaire et admin.
Les photos sont stockées sur Cloudinary.
"""
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.modeles.espace import Espace
from app.modeles.reservation import reservations_espaces
from app.schemas.espace import EspaceCreation, EspaceModification, EspaceReponse
from app.securite import exiger_roles
from app.televersement import supprimer_image, televerser_image

router = APIRouter(prefix="/espaces", tags=["Espaces"])

ROLES_GESTION = Depends(exiger_roles("gestionnaire", "admin"))


def _espace_ou_404(session: Session, id_espace: int) -> Espace:
    espace = session.get(Espace, id_espace)
    if espace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Espace introuvable")
    return espace


@router.get("", response_model=list[EspaceReponse])
def lister_espaces(
    disponible: Optional[bool] = Query(None, description="Filtrer par disponibilité"),
    type: Optional[str] = Query(None, description="Filtrer par type d'espace"),
    session: Session = Depends(obtenir_session),
):
    """Liste les espaces (accès public). Filtres optionnels : disponibilité et type."""
    requete = select(Espace).order_by(Espace.nom)
    if disponible is not None:
        requete = requete.where(Espace.disponible == disponible)
    if type is not None:
        requete = requete.where(Espace.type == type)
    return session.scalars(requete).all()


@router.get("/{id_espace}", response_model=EspaceReponse)
def obtenir_espace(id_espace: int, session: Session = Depends(obtenir_session)):
    """Détail d'un espace (accès public)."""
    return _espace_ou_404(session, id_espace)


@router.post("", response_model=EspaceReponse, status_code=status.HTTP_201_CREATED, dependencies=[ROLES_GESTION])
def creer_espace(donnees: EspaceCreation, session: Session = Depends(obtenir_session)):
    """Crée un nouvel espace (gestionnaire ou admin)."""
    espace = Espace(**donnees.model_dump())
    session.add(espace)
    session.commit()
    session.refresh(espace)
    return espace


@router.put("/{id_espace}", response_model=EspaceReponse, dependencies=[ROLES_GESTION])
def modifier_espace(id_espace: int, donnees: EspaceModification, session: Session = Depends(obtenir_session)):
    """Modifie un espace existant (gestionnaire ou admin)."""
    champs_fournis = donnees.model_dump(exclude_unset=True)
    if not champs_fournis:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Aucune donnée à modifier")

    espace = _espace_ou_404(session, id_espace)
    for champ, valeur in champs_fournis.items():
        setattr(espace, champ, valeur)
    session.commit()
    session.refresh(espace)
    return espace


@router.post("/{id_espace}/photo", response_model=EspaceReponse, dependencies=[ROLES_GESTION])
def definir_photo_espace(
    id_espace: int,
    fichier: UploadFile = File(..., description="Image JPEG, PNG ou WebP"),
    session: Session = Depends(obtenir_session),
):
    """Téléverse (ou remplace) la photo d'un espace sur Cloudinary."""
    espace = _espace_ou_404(session, id_espace)
    ancienne = espace.photo_public_id

    image = televerser_image(fichier, "espaces")
    espace.photo_url = image.url
    espace.photo_public_id = image.public_id
    session.commit()
    session.refresh(espace)

    supprimer_image(ancienne)  # après le commit : on ne perd jamais l'ancienne photo si la base échoue
    return espace


@router.delete("/{id_espace}/photo", response_model=EspaceReponse, dependencies=[ROLES_GESTION])
def retirer_photo_espace(id_espace: int, session: Session = Depends(obtenir_session)):
    """Retire la photo d'un espace (et la supprime de Cloudinary)."""
    espace = _espace_ou_404(session, id_espace)
    ancienne = espace.photo_public_id
    espace.photo_url = None
    espace.photo_public_id = None
    session.commit()
    session.refresh(espace)
    supprimer_image(ancienne)
    return espace


@router.delete("/{id_espace}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[ROLES_GESTION])
def supprimer_espace(id_espace: int, session: Session = Depends(obtenir_session)):
    """
    Supprime un espace, UNIQUEMENT s'il n'a aucune réservation associée.
    Sinon on refuse (protection de l'intégrité) : mieux vaut le désactiver.
    """
    espace = _espace_ou_404(session, id_espace)

    nb_reservations = session.scalar(
        select(func.count()).select_from(reservations_espaces).where(reservations_espaces.c.id_espace == id_espace)
    )
    if nb_reservations:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Impossible de supprimer « {espace.nom} » : "
                f"{nb_reservations} réservation(s) y sont liées. Désactivez-le plutôt."
            ),
        )

    ancienne = espace.photo_public_id
    session.delete(espace)
    session.commit()
    supprimer_image(ancienne)
    return None
