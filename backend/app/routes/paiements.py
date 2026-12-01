"""
Routes de gestion des paiements.

Logique métier :
- Paiement mobile (Wave / Orange Money) : le client envoie l'argent au numéro du gérant, puis DÉCLARE
  son paiement avec l'identifiant de transaction (statut 'en_verification'). Le gestionnaire compare avec
  son relevé et confirme la réception ('confirme') ou refuse ('rejete').
- Le gestionnaire peut aussi enregistrer directement un paiement reçu en personne (espèces…) : 'confirme'.
- Une réservation passe de 'validee' à 'confirmee' quand l'acompte (60 % du TTC) est vérifié.
- La somme des paiements vérifiés (ou en cours de vérification) ne peut jamais dépasser le montant total.
- Quand la réservation est soldée, les points de fidélité sont attribués dans la MÊME transaction.
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.configuration import configuration
from app.finance import attribuer_points_si_solde, confirmer_si_acompte_verse, etat_financier
from app.journalisation import enregistrer_log
from app.modeles.paiement import Paiement
from app.modeles.reservation import Reservation
from app.modeles.utilisateur import Utilisateur
from app.schemas.paiement import (
    EtatFinancier, MoyenPaiement, PaiementAVerifier, PaiementCreation, PaiementDeclaration,
    PaiementReponse, PaiementVerification,
)
from app.securite import exiger_roles, utilisateur_courant

router = APIRouter(prefix="/paiements", tags=["Paiements"])

GESTION = exiger_roles("gestionnaire", "admin")


def _reservation_verrouillee(session: Session, id_reservation: int) -> Reservation:
    """Verrou sur la réservation : des paiements simultanés ne peuvent pas dépasser le total."""
    reservation = session.scalar(
        select(Reservation).where(Reservation.id_reservation == id_reservation).with_for_update()
    )
    if reservation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Réservation introuvable")
    return reservation


def _restant_disponible(etat: dict) -> float:
    """Restant à payer, déduction faite des paiements déjà déclarés et en attente de vérification."""
    return round(etat["montant_restant"] - etat["montant_en_verification"], 2)


# ---------------------------------------------------------------- Client
@router.get("/moyens", response_model=list[MoyenPaiement])
def moyens_de_paiement(_: Utilisateur = Depends(utilisateur_courant)):
    """Moyens de paiement mobile et numéro du gérant (en attendant l'intégration des API)."""
    return [
        MoyenPaiement(mode_paiement="wave", libelle="Wave",
                      numero=configuration.NUMERO_WAVE or None, titulaire=configuration.TITULAIRE_PAIEMENT),
        MoyenPaiement(mode_paiement="orange_money", libelle="Orange Money",
                      numero=configuration.NUMERO_ORANGE_MONEY or None, titulaire=configuration.TITULAIRE_PAIEMENT),
    ]


@router.post("/declarer", response_model=PaiementReponse, status_code=status.HTTP_201_CREATED)
def declarer_paiement(
    donnees: PaiementDeclaration,
    utilisateur: Utilisateur = Depends(exiger_roles("client")),
    session: Session = Depends(obtenir_session),
):
    """Le client déclare avoir envoyé un paiement mobile ; le gestionnaire le vérifiera."""
    reservation = _reservation_verrouillee(session, donnees.id_reservation)
    if reservation.id_client != utilisateur.id_utilisateur:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Réservation introuvable")
    if reservation.statut == "en_attente":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Votre réservation doit d'abord être validée par le gestionnaire"
        )
    if reservation.statut not in ("validee", "confirmee"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Paiement impossible : réservation {reservation.statut}")

    etat = etat_financier(session, reservation)
    restant = _restant_disponible(etat)
    if donnees.montant > restant + 0.01:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Montant trop élevé. Reste à payer : {restant:.0f} FCFA")

    reference = donnees.reference.strip().upper()
    paiement = Paiement(
        id_reservation=donnees.id_reservation, montant=donnees.montant, mode_paiement=donnees.mode_paiement,
        type_paiement=donnees.type_paiement, statut="en_verification", reference=reference,
        telephone_payeur=donnees.telephone_payeur,
    )
    session.add(paiement)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Cet identifiant de transaction a déjà été utilisé pour un autre paiement"
        )
    session.refresh(paiement)
    return paiement


# ------------------------------------------------------------- Gestionnaire
@router.get("/a-verifier", response_model=list[PaiementAVerifier], dependencies=[Depends(GESTION)])
def lister_paiements_a_verifier(
    statut: str = Query("en_verification", pattern="^(en_verification|confirme|rejete|tous)$"),
    session: Session = Depends(obtenir_session),
):
    """Paiements mobiles déclarés par les clients, avec ce qu'il faut pour les comparer au relevé."""
    requete = (
        select(Paiement, Reservation, Utilisateur)
        .join(Reservation, Reservation.id_reservation == Paiement.id_reservation)
        .outerjoin(Utilisateur, Utilisateur.id_utilisateur == Reservation.id_client)
        .where(Paiement.mode_paiement.in_(("wave", "orange_money")), Paiement.telephone_payeur.is_not(None))
        .order_by(Paiement.date_paiement.desc())
    )
    if statut != "tous":
        requete = requete.where(Paiement.statut == statut)
    resultats = []
    for paiement, reservation, client in session.execute(requete).all():
        ligne = PaiementAVerifier.model_validate(paiement)
        ligne.client_nom = client.nom_complet if client else reservation.client_nom
        ligne.client_telephone = paiement.telephone_payeur
        ligne.montant_reservation_ttc = float(reservation.montant_total)
        ligne.statut_reservation = reservation.statut
        resultats.append(ligne)
    return resultats


@router.put("/{id_paiement}/verifier", response_model=PaiementReponse)
def verifier_paiement(
    id_paiement: int,
    donnees: PaiementVerification,
    session: Session = Depends(obtenir_session),
    gestionnaire: Utilisateur = Depends(GESTION),
):
    """
    Le gestionnaire confirme que l'argent est bien arrivé sur son compte (comparaison des identifiants
    de transaction) ou refuse le paiement. La confirmation de l'acompte confirme la réservation.
    """
    paiement = session.get(Paiement, id_paiement)
    if paiement is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Paiement introuvable")
    reservation = _reservation_verrouillee(session, paiement.id_reservation)
    session.refresh(paiement)
    if paiement.statut != "en_verification":
        raise HTTPException(status.HTTP_409_CONFLICT, "Ce paiement a déjà été vérifié")

    if donnees.accepte:
        if donnees.montant_recu is not None:
            paiement.montant = donnees.montant_recu
        etat = etat_financier(session, reservation)
        if float(paiement.montant) > etat["montant_restant"] + 0.01:
            raise HTTPException(
                status.HTTP_409_CONFLICT, f"Montant trop élevé. Restant à payer : {etat['montant_restant']:.0f} FCFA"
            )
        paiement.statut = "confirme"
    else:
        paiement.statut = "rejete"
        paiement.motif_rejet = donnees.motif_rejet

    paiement.id_verificateur = gestionnaire.id_utilisateur
    paiement.date_verification = datetime.now()
    session.flush()

    if paiement.statut == "confirme":
        confirmer_si_acompte_verse(session, reservation)
        attribuer_points_si_solde(session, reservation)
    enregistrer_log(session, gestionnaire.id_utilisateur, f"paiement_{paiement.statut}", "paiement",
                    id_paiement, f"{paiement.mode_paiement} {paiement.reference or ''}".strip())
    session.commit()
    session.refresh(paiement)
    return paiement


@router.post("", response_model=PaiementReponse, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(GESTION)])
def enregistrer_paiement(donnees: PaiementCreation, session: Session = Depends(obtenir_session)):
    """Le gestionnaire enregistre un paiement reçu en personne (statut 'confirme' directement)."""
    reservation = _reservation_verrouillee(session, donnees.id_reservation)

    if reservation.statut in ("annulee", "terminee"):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Impossible d'enregistrer un paiement sur une réservation {reservation.statut}",
        )
    if donnees.type_paiement == "solde" and reservation.statut not in ("validee", "confirmee"):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Le solde ne peut être réglé qu'après validation de la réservation"
        )

    etat = etat_financier(session, reservation)
    restant = _restant_disponible(etat)
    if donnees.montant > restant + 0.01:  # tolérance d'arrondi
        raise HTTPException(status.HTTP_409_CONFLICT, f"Montant trop élevé. Restant à payer : {restant:.0f} FCFA")

    paiement = Paiement(
        id_reservation=donnees.id_reservation, montant=donnees.montant, mode_paiement=donnees.mode_paiement,
        type_paiement=donnees.type_paiement, statut="confirme", reference=donnees.reference,
    )
    session.add(paiement)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Cet identifiant de transaction a déjà été utilisé pour un autre paiement"
        )

    confirmer_si_acompte_verse(session, reservation)
    attribuer_points_si_solde(session, reservation)
    session.commit()
    session.refresh(paiement)
    return paiement


@router.get("/reservation/{id_reservation}", response_model=EtatFinancier)
def etat_financier_reservation(
    id_reservation: int,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """État financier d'une réservation. Le client ne peut consulter que ses propres réservations."""
    reservation = session.get(Reservation, id_reservation)
    if reservation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Réservation introuvable")

    if utilisateur.role == "client" and reservation.id_client != utilisateur.id_utilisateur:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Vous ne pouvez consulter que vos propres réservations")
    return etat_financier(session, reservation)


@router.get("", response_model=list[PaiementReponse], dependencies=[Depends(GESTION)])
def lister_paiements(session: Session = Depends(obtenir_session)):
    """Liste tous les paiements (gestionnaire / admin)."""
    return session.scalars(select(Paiement).order_by(Paiement.date_paiement.desc())).all()
