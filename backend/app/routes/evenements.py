"""
Événements organisés par Liberté Center.
Lecture et inscription : publiques (visiteurs non connectés compris).
Création / modification / photo / liste des inscrits : gestionnaire et admin.
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.journalisation import enregistrer_log
from app.modeles.evenement import Evenement, InscriptionEvenement
from app.modeles.espace import Espace
from app.modeles.utilisateur import Utilisateur
from app.schemas.evenement import (
    EvenementCreation, EvenementModification, EvenementReponse, InscriptionCreation, InscriptionReponse,
)
from app.securite import exiger_roles
from app.televersement import supprimer_image, televerser_image

router = APIRouter(prefix="/evenements", tags=["Événements"])

GESTION = exiger_roles("gestionnaire", "admin")


def _evenement_ou_404(session: Session, id_evenement: int, *, verrou: bool = False) -> Evenement:
    requete = select(Evenement).where(Evenement.id_evenement == id_evenement)
    if verrou:
        requete = requete.with_for_update()
    evenement = session.scalar(requete)
    if evenement is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Événement introuvable")
    return evenement


def _places_prises(session: Session, ids: list[int]) -> dict[int, int]:
    if not ids:
        return {}
    lignes = session.execute(
        select(InscriptionEvenement.id_evenement, func.coalesce(func.sum(InscriptionEvenement.nb_places), 0))
        .where(InscriptionEvenement.id_evenement.in_(ids))
        .group_by(InscriptionEvenement.id_evenement)
    ).all()
    return {i: int(n) for i, n in lignes}


def _vers_reponse(session: Session, evenements: list[Evenement]) -> list[EvenementReponse]:
    prises = _places_prises(session, [e.id_evenement for e in evenements])
    reponses = []
    for e in evenements:
        r = EvenementReponse.model_validate(e)
        r.places_prises = prises.get(e.id_evenement, 0)
        reponses.append(r)
    return reponses


def _verifier_espace(session: Session, id_espace: Optional[int]) -> None:
    if id_espace is not None and session.get(Espace, id_espace) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Espace introuvable")


# ---------------------------------------------------------------- Public
@router.get("", response_model=list[EvenementReponse])
def lister_evenements(
    inclure_termines: bool = Query(True, description="Inclure les événements terminés"),
    limite: int = Query(24, ge=1, le=100),
    session: Session = Depends(obtenir_session),
):
    """Événements publiés : à venir / en cours d'abord (du plus proche), puis terminés (du plus récent)."""
    maintenant = datetime.now()
    a_venir = session.scalars(
        select(Evenement).where(Evenement.publie.is_(True), Evenement.date_fin >= maintenant)
        .order_by(Evenement.date_debut).limit(limite)
    ).all()
    termines = []
    if inclure_termines:
        termines = session.scalars(
            select(Evenement).where(Evenement.publie.is_(True), Evenement.date_fin < maintenant)
            .order_by(Evenement.date_debut.desc()).limit(limite)
        ).all()
    return _vers_reponse(session, [*a_venir, *termines])


@router.get("/gestion", response_model=list[EvenementReponse], dependencies=[Depends(GESTION)])
def lister_evenements_gestion(session: Session = Depends(obtenir_session)):
    """Tous les événements, publiés ou non (espace de gestion)."""
    evenements = session.scalars(select(Evenement).order_by(Evenement.date_debut.desc())).all()
    return _vers_reponse(session, list(evenements))


@router.get("/{id_evenement}", response_model=EvenementReponse)
def obtenir_evenement(id_evenement: int, session: Session = Depends(obtenir_session)):
    evenement = _evenement_ou_404(session, id_evenement)
    if not evenement.publie:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Événement introuvable")
    return _vers_reponse(session, [evenement])[0]


@router.post("/{id_evenement}/inscriptions", response_model=InscriptionReponse, status_code=status.HTTP_201_CREATED)
def s_inscrire(id_evenement: int, donnees: InscriptionCreation, session: Session = Depends(obtenir_session)):
    """Inscription publique. L'événement est verrouillé le temps de contrôler les places (pas de sur-réservation)."""
    evenement = _evenement_ou_404(session, id_evenement, verrou=True)
    if not evenement.publie:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Événement introuvable")
    if datetime.now() > evenement.date_fin:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet événement est terminé")
    if not evenement.inscription_ouverte:
        raise HTTPException(status.HTTP_409_CONFLICT, "Les inscriptions sont fermées pour cet événement")
    if evenement.places_max is not None:
        prises = _places_prises(session, [id_evenement]).get(id_evenement, 0)
        restantes = evenement.places_max - prises
        if donnees.nb_places > restantes:
            detail = "Événement complet" if restantes <= 0 else f"Il ne reste que {restantes} place(s)"
            raise HTTPException(status.HTTP_409_CONFLICT, detail)

    inscription = InscriptionEvenement(id_evenement=id_evenement, **donnees.model_dump())
    session.add(inscription)
    session.commit()
    session.refresh(inscription)
    return inscription


# --------------------------------------------------------------- Gestion
@router.post("", response_model=EvenementReponse, status_code=status.HTTP_201_CREATED)
def creer_evenement(
    donnees: EvenementCreation,
    session: Session = Depends(obtenir_session),
    utilisateur: Utilisateur = Depends(GESTION),
):
    _verifier_espace(session, donnees.id_espace)
    evenement = Evenement(**donnees.model_dump(), id_createur=utilisateur.id_utilisateur)
    session.add(evenement)
    session.flush()
    enregistrer_log(session, utilisateur.id_utilisateur, "creation_evenement", "evenement",
                    evenement.id_evenement, evenement.titre)
    session.commit()
    session.refresh(evenement)
    return _vers_reponse(session, [evenement])[0]


@router.put("/{id_evenement}", response_model=EvenementReponse)
def modifier_evenement(
    id_evenement: int,
    donnees: EvenementModification,
    session: Session = Depends(obtenir_session),
    utilisateur: Utilisateur = Depends(GESTION),
):
    champs = donnees.model_dump(exclude_unset=True)
    if not champs:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Aucune donnée à modifier")
    evenement = _evenement_ou_404(session, id_evenement)
    _verifier_espace(session, champs.get("id_espace"))
    for champ, valeur in champs.items():
        setattr(evenement, champ, valeur)
    if evenement.date_fin < evenement.date_debut:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "La fin doit être après le début")
    if evenement.places_max is not None:
        prises = _places_prises(session, [id_evenement]).get(id_evenement, 0)
        if evenement.places_max < prises:
            raise HTTPException(
                status.HTTP_409_CONFLICT, f"{prises} place(s) sont déjà réservées : capacité trop basse"
            )
    enregistrer_log(session, utilisateur.id_utilisateur, "modification_evenement", "evenement",
                    id_evenement, evenement.titre)
    session.commit()
    session.refresh(evenement)
    return _vers_reponse(session, [evenement])[0]


@router.post("/{id_evenement}/photo", response_model=EvenementReponse, dependencies=[Depends(GESTION)])
def definir_photo_evenement(
    id_evenement: int,
    fichier: UploadFile = File(..., description="Image JPEG, PNG ou WebP"),
    session: Session = Depends(obtenir_session),
):
    evenement = _evenement_ou_404(session, id_evenement)
    ancienne = evenement.photo_public_id
    image = televerser_image(fichier, "evenements")
    evenement.photo_url = image.url
    evenement.photo_public_id = image.public_id
    session.commit()
    session.refresh(evenement)
    supprimer_image(ancienne)
    return _vers_reponse(session, [evenement])[0]


@router.delete("/{id_evenement}/photo", response_model=EvenementReponse, dependencies=[Depends(GESTION)])
def retirer_photo_evenement(id_evenement: int, session: Session = Depends(obtenir_session)):
    evenement = _evenement_ou_404(session, id_evenement)
    ancienne = evenement.photo_public_id
    evenement.photo_url = None
    evenement.photo_public_id = None
    session.commit()
    session.refresh(evenement)
    supprimer_image(ancienne)
    return _vers_reponse(session, [evenement])[0]


@router.get("/{id_evenement}/inscriptions", response_model=list[InscriptionReponse],
            dependencies=[Depends(GESTION)])
def lister_inscriptions(id_evenement: int, session: Session = Depends(obtenir_session)):
    _evenement_ou_404(session, id_evenement)
    return session.scalars(
        select(InscriptionEvenement).where(InscriptionEvenement.id_evenement == id_evenement)
        .order_by(InscriptionEvenement.date_creation)
    ).all()


@router.delete("/{id_evenement}/inscriptions/{id_inscription}", status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(GESTION)])
def supprimer_inscription(id_evenement: int, id_inscription: int, session: Session = Depends(obtenir_session)):
    inscription = session.get(InscriptionEvenement, id_inscription)
    if inscription is None or inscription.id_evenement != id_evenement:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Inscription introuvable")
    session.delete(inscription)
    session.commit()
    return None


@router.delete("/{id_evenement}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_evenement(
    id_evenement: int,
    session: Session = Depends(obtenir_session),
    utilisateur: Utilisateur = Depends(GESTION),
):
    evenement = _evenement_ou_404(session, id_evenement)
    ancienne = evenement.photo_public_id
    enregistrer_log(session, utilisateur.id_utilisateur, "suppression_evenement", "evenement",
                    id_evenement, evenement.titre)
    session.delete(evenement)
    session.commit()
    supprimer_image(ancienne)
    return None
