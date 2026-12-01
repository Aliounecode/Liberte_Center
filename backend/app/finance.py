"""
Règles financières partagées entre les routes de paiements et de réservations.

Cycle de vie d'une réservation :
  en_attente  -> le client a fait sa demande
  validee     -> le gestionnaire a accepté (en attente du paiement)
  confirmee   -> le paiement (au moins l'acompte de 60 % du TTC) a été VÉRIFIÉ par le gestionnaire
  terminee / annulee
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.fidelite import calculer_points
from app.modeles.paiement import Paiement
from app.modeles.point_historique import PointHistorique
from app.modeles.reservation import Reservation
from app.modeles.utilisateur import Utilisateur
from app.schemas.paiement import EtatFinancier, PaiementReponse

TAUX_ACOMPTE = 0.60


def etat_financier(session: Session, reservation: Reservation) -> dict:
    """État financier d'une réservation. Seuls les paiements vérifiés ('confirme') comptent comme payés."""
    paiements = session.scalars(
        select(Paiement).where(Paiement.id_reservation == reservation.id_reservation).order_by(Paiement.date_paiement)
    ).all()

    montant_total = float(reservation.montant_total)
    montant_paye = sum(float(p.montant) for p in paiements if p.statut == "confirme")
    montant_en_verification = sum(float(p.montant) for p in paiements if p.statut == "en_verification")
    montant_acompte = round(montant_total * TAUX_ACOMPTE, 2)
    montant_restant = round(montant_total - montant_paye, 2)

    return EtatFinancier(
        id_reservation=reservation.id_reservation,
        montant_total=montant_total,
        montant_acompte_attendu=montant_acompte,
        montant_paye=round(montant_paye, 2),
        montant_en_verification=round(montant_en_verification, 2),
        montant_restant=montant_restant,
        est_solde=montant_restant <= 0,
        acompte_verse=montant_paye + 0.01 >= montant_acompte,
        paiements=[PaiementReponse.model_validate(p) for p in paiements],
    ).model_dump()


def confirmer_si_acompte_verse(session: Session, reservation: Reservation) -> None:
    """Passe la réservation de 'validee' à 'confirmee' dès que l'acompte est vérifié. Ne commit pas."""
    if reservation.statut == "validee" and etat_financier(session, reservation)["acompte_verse"]:
        reservation.statut = "confirmee"


def attribuer_points_si_solde(session: Session, reservation: Reservation) -> None:
    """
    Si la réservation est entièrement payée ET a un client avec compte,
    attribue les points de fidélité (une seule fois). Ne commit pas.
    """
    if reservation.id_client is None:
        return  # client de passage : pas de points

    if not etat_financier(session, reservation)["est_solde"]:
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
