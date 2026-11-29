"""
Routes de gestion des paiements.

Logique métier :
- Seul le gestionnaire (ou admin) enregistre les paiements reçus.
- L'acompte (60 %) peut être versé dès la création (réservation 'en_attente').
- Le solde se paie après validation (réservation 'validee').
- La somme des paiements confirmés ne peut jamais dépasser le montant total.
- Quand la réservation est soldée, les points de fidélité sont attribués
  dans la MÊME transaction que le paiement (tout ou rien).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.fidelite import calculer_points
from app.modeles.paiement import Paiement
from app.modeles.point_historique import PointHistorique
from app.modeles.reservation import Reservation
from app.modeles.utilisateur import Utilisateur
from app.schemas.paiement import EtatFinancier, PaiementCreation, PaiementReponse
from app.securite import exiger_roles, utilisateur_courant

router = APIRouter(prefix="/paiements", tags=["Paiements"])

TAUX_ACOMPTE = 0.60


def _etat_financier(session: Session, reservation: Reservation) -> dict:
    """Calcule l'état financier complet d'une réservation."""
    paiements = session.scalars(
        select(Paiement).where(Paiement.id_reservation == reservation.id_reservation).order_by(Paiement.date_paiement)
    ).all()

    montant_total = float(reservation.montant_total)
    montant_paye = sum(float(p.montant) for p in paiements if p.statut == "confirme")
    montant_acompte = round(montant_total * TAUX_ACOMPTE, 2)
    montant_restant = round(montant_total - montant_paye, 2)

    return {
        "id_reservation": reservation.id_reservation,
        "montant_total": montant_total,
        "montant_acompte_attendu": montant_acompte,
        "montant_paye": round(montant_paye, 2),
        "montant_restant": montant_restant,
        "est_solde": montant_restant <= 0,
        "acompte_verse": montant_paye >= montant_acompte,
        "paiements": [PaiementReponse.model_validate(p) for p in paiements],
    }


def _attribuer_points_si_solde(session: Session, reservation: Reservation) -> None:
    """
    Si la réservation est entièrement payée ET a un client avec compte,
    attribue les points de fidélité (une seule fois). Ne commit pas.
    """
    if reservation.id_client is None:
        return  # client de passage : pas de points

    if not _etat_financier(session, reservation)["est_solde"]:
        return

    deja_attribue = session.scalar(
        select(PointHistorique.id_point).where(PointHistorique.id_reservation == reservation.id_reservation).limit(1)
    )
    if deja_attribue is not None:
        return

    points = calculer_points(float(reservation.montant_total))
    if points <= 0:
        return

    client = session.get(Utilisateur, reservation.id_client)
    client.points_fidelite += points
    session.add(
        PointHistorique(
            id_client=reservation.id_client,
            id_reservation=reservation.id_reservation,
            points=points,
            motif=f"Réservation #{reservation.id_reservation} soldée",
        )
    )


@router.post(
    "",
    response_model=PaiementReponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def enregistrer_paiement(donnees: PaiementCreation, session: Session = Depends(obtenir_session)):
    """Le gestionnaire enregistre un paiement reçu (statut 'confirme')."""
    # Verrou sur la réservation : deux paiements simultanés ne peuvent pas dépasser le total
    reservation = session.scalar(
        select(Reservation).where(Reservation.id_reservation == donnees.id_reservation).with_for_update()
    )
    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")

    if reservation.statut in ("annulee", "terminee"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Impossible d'enregistrer un paiement sur une réservation {reservation.statut}",
        )

    if donnees.type_paiement == "solde" and reservation.statut != "validee":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Le solde ne peut être réglé qu'après validation de la réservation",
        )

    etat = _etat_financier(session, reservation)
    if donnees.montant > etat["montant_restant"] + 0.01:  # tolérance d'arrondi
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Montant trop élevé. Restant à payer : {etat['montant_restant']:.0f} FCFA",
        )

    paiement = Paiement(
        id_reservation=donnees.id_reservation,
        montant=donnees.montant,
        mode_paiement=donnees.mode_paiement,
        type_paiement=donnees.type_paiement,
        statut="confirme",
        reference=donnees.reference,
    )
    session.add(paiement)
    session.flush()

    _attribuer_points_si_solde(session, reservation)
    session.commit()
    session.refresh(paiement)
    return paiement


@router.get("/reservation/{id_reservation}", response_model=EtatFinancier)
def etat_financier_reservation(
    id_reservation: int,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """
    État financier d'une réservation : total, payé, restant, statut.
    Le client ne peut consulter que ses propres réservations.
    """
    reservation = session.get(Reservation, id_reservation)
    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")

    if utilisateur.role == "client" and reservation.id_client != utilisateur.id_utilisateur:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous ne pouvez consulter que vos propres réservations",
        )
    return _etat_financier(session, reservation)


@router.get(
    "",
    response_model=list[PaiementReponse],
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def lister_paiements(session: Session = Depends(obtenir_session)):
    """Liste tous les paiements (gestionnaire / admin)."""
    return session.scalars(select(Paiement).order_by(Paiement.date_paiement.desc())).all()
