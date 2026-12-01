"""
Demandes d'événements sur mesure.
Le client décrit son projet ; la direction (gestionnaire / admin) consulte la disponibilité,
puis accepte (avec un montant et un espace) ou refuse (avec un motif).
"""
from datetime import datetime, time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.journalisation import enregistrer_log
from app.modeles.espace import Espace
from app.modeles.evenement import DemandeEvenement, Evenement
from app.modeles.reservation import Reservation, reservations_espaces
from app.modeles.utilisateur import Utilisateur
from app.schemas.evenement import DemandeCreation, DemandeReponse, DemandeTraitement
from app.securite import exiger_roles


router = APIRouter(prefix="/demandes-evenements", tags=["Demandes d'événements"])

GESTION = exiger_roles("gestionnaire", "admin")


def _demande_ou_404(session: Session, id_demande: int) -> DemandeEvenement:
    demande = session.get(DemandeEvenement, id_demande)
    if demande is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Demande introuvable")
    return demande


def _vers_reponse(session: Session, demandes: list[DemandeEvenement]) -> list[DemandeReponse]:
    ids = {d.id_client for d in demandes}
    noms = {}
    if ids:
        noms = {u.id_utilisateur: u.nom_complet
                for u in session.scalars(select(Utilisateur).where(Utilisateur.id_utilisateur.in_(ids)))}
    reponses = []
    for d in demandes:
        r = DemandeReponse.model_validate(d)
        r.client_nom = noms.get(d.id_client)
        reponses.append(r)
    return reponses


# ---------------------------------------------------------------- Client
@router.post("", response_model=DemandeReponse, status_code=status.HTTP_201_CREATED)
def creer_demande(
    donnees: DemandeCreation,
    session: Session = Depends(obtenir_session),
    utilisateur: Utilisateur = Depends(exiger_roles("client")),
):
    demande = DemandeEvenement(**donnees.model_dump(), id_client=utilisateur.id_utilisateur)
    session.add(demande)
    session.commit()
    session.refresh(demande)
    return _vers_reponse(session, [demande])[0]


@router.get("/mes-demandes", response_model=list[DemandeReponse])
def mes_demandes(
    session: Session = Depends(obtenir_session),
    utilisateur: Utilisateur = Depends(exiger_roles("client")),
):
    demandes = session.scalars(
        select(DemandeEvenement).where(DemandeEvenement.id_client == utilisateur.id_utilisateur)
        .order_by(DemandeEvenement.date_creation.desc())
    ).all()
    return _vers_reponse(session, list(demandes))


@router.put("/{id_demande}/annuler", response_model=DemandeReponse)
def annuler_demande(
    id_demande: int,
    session: Session = Depends(obtenir_session),
    utilisateur: Utilisateur = Depends(exiger_roles("client")),
):
    demande = _demande_ou_404(session, id_demande)
    if demande.id_client != utilisateur.id_utilisateur:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Demande introuvable")
    if demande.statut != "en_attente":
        raise HTTPException(status.HTTP_409_CONFLICT, "Seule une demande en attente peut être annulée")
    demande.statut = "annulee"
    session.commit()
    session.refresh(demande)
    return _vers_reponse(session, [demande])[0]


# --------------------------------------------------------------- Direction
@router.get("", response_model=list[DemandeReponse], dependencies=[Depends(GESTION)])
def lister_demandes(
    statut: Optional[str] = Query(None),
    session: Session = Depends(obtenir_session),
):
    requete = select(DemandeEvenement).order_by(DemandeEvenement.date_souhaitee)
    if statut:
        requete = requete.where(DemandeEvenement.statut == statut)
    return _vers_reponse(session, list(session.scalars(requete).all()))


@router.get("/{id_demande}/disponibilite", dependencies=[Depends(GESTION)])
def disponibilite(id_demande: int, session: Session = Depends(obtenir_session)):
    """
    Aide à la décision : pour la date souhaitée, quels espaces sont libres (ni réservés, ni utilisés
    par un autre événement), lesquels sont assez grands, et ce qui est déjà prévu ce jour-là.
    """
    demande = _demande_ou_404(session, id_demande)
    jour = demande.date_souhaitee
    debut_jour = datetime.combine(jour, time.min)
    fin_jour = datetime.combine(jour, time.max)

    reservations = session.execute(
        select(Reservation.id_reservation, Reservation.statut, reservations_espaces.c.id_espace)
        .join(reservations_espaces, reservations_espaces.c.id_reservation == Reservation.id_reservation)
        .where(Reservation.statut.in_(("en_attente", "validee", "confirmee")),
               Reservation.date_debut <= jour, Reservation.date_fin >= jour)
    ).all()
    evenements = session.scalars(
        select(Evenement).where(Evenement.date_debut <= fin_jour, Evenement.date_fin >= debut_jour)
    ).all()

    occupes = {r.id_espace for r in reservations} | {e.id_espace for e in evenements if e.id_espace}
    espaces = session.scalars(select(Espace).where(Espace.disponible.is_(True)).order_by(Espace.capacite)).all()
    return {
        "date": jour,
        "nb_invites": demande.nb_invites,
        "espaces": [
            {
                "id_espace": e.id_espace, "nom": e.nom, "type": e.type, "capacite": e.capacite,
                "libre": e.id_espace not in occupes,
                "assez_grand": e.capacite >= demande.nb_invites,
            }
            for e in espaces
        ],
        "evenements_ce_jour": [
            {"id_evenement": e.id_evenement, "titre": e.titre, "date_debut": e.date_debut, "date_fin": e.date_fin}
            for e in evenements
        ],
        "nb_reservations_ce_jour": len({r.id_reservation for r in reservations}),
    }


@router.put("/{id_demande}/traiter", response_model=DemandeReponse)
def traiter_demande(
    id_demande: int,
    donnees: DemandeTraitement,
    session: Session = Depends(obtenir_session),
    utilisateur: Utilisateur = Depends(GESTION),
):
    demande = _demande_ou_404(session, id_demande)
    if demande.statut != "en_attente":
        raise HTTPException(status.HTTP_409_CONFLICT, "Cette demande a déjà été traitée")
    if donnees.id_espace is not None and session.get(Espace, donnees.id_espace) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Espace introuvable")

    demande.statut = donnees.statut
    demande.reponse_direction = donnees.reponse_direction
    demande.montant_propose = donnees.montant_propose
    demande.id_espace = donnees.id_espace
    demande.id_traiteur = utilisateur.id_utilisateur
    demande.date_traitement = datetime.now()
    enregistrer_log(session, utilisateur.id_utilisateur, f"demande_evenement_{donnees.statut}",
                    "demande_evenement", id_demande, demande.titre)
    session.commit()
    session.refresh(demande)
    return _vers_reponse(session, [demande])[0]
