"""
Routes de gestion des réservations d'espaces.

Logique métier :
- Le client crée une réservation (statut 'en_attente').
- Créneaux : journée entière 09h-18h, matin 09h-13h, après-midi 14h-18h.
- Le montant est calculé automatiquement : prix HT × durée × nombre d'espaces, puis TVA 18 % → TTC.
- L'acompte représente 60 % du montant TTC.
- Le gestionnaire valide ('validee') ou annule ('annulee') la réservation.
- Après paiement vérifié (acompte 60 % du TTC), la réservation devient 'confirmee' (voir app/finance.py).
- Avant validation, on vérifie qu'aucun espace n'est déjà réservé sur la période.
"""
from datetime import date, datetime, time
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.base_de_donnees import obtenir_session
from app.modeles.espace import Espace
from app.modeles.reservation import Reservation, reservations_espaces
from app.modeles.utilisateur import Utilisateur
from app.schemas.reservation import (
    ReservationComptoir,
    Devis,
    ReservationCreation,
    ReservationDecision,
    ReservationReponse,
)
from app.finance import confirmer_si_acompte_verse
from app.securite import exiger_roles, utilisateur_courant
from app.tarification import TAUX_TVA, calculer_ttc, horaires

router = APIRouter(prefix="/reservations", tags=["Réservations"])

TAUX_ACOMPTE = 0.60


# =====================================================================
# Fonctions utilitaires
# =====================================================================
def _calculer_duree(date_debut: date, date_fin: date, type_location: str) -> int:
    """Nombre d'unités facturées. Pour demi-journée et journée, on compte les jours."""
    nb_jours = (date_fin - date_debut).days + 1  # inclusif
    if type_location == "mois":
        return max(round(nb_jours / 30), 1)
    return max(nb_jours, 1)


def _vers_reponse(r: Reservation) -> dict:
    """Transforme une réservation ORM en dictionnaire conforme à ReservationReponse."""
    return {
        "id_reservation": r.id_reservation,
        "id_client": r.id_client,
        "id_gestionnaire": r.id_gestionnaire,
        "client_nom": r.client_nom,
        "client_telephone": r.client_telephone,
        "client_compte_nom": r.client.nom_complet if r.client else None,
        "gestionnaire_nom": r.gestionnaire.nom_complet if r.gestionnaire else None,
        "date_debut": r.date_debut,
        "date_fin": r.date_fin,
        "type_location": r.type_location,
        "creneau": r.creneau,
        "heure_debut": r.heure_debut,
        "heure_fin": r.heure_fin,
        "statut": r.statut,
        "montant_ht": float(r.montant_ht),
        "montant_tva": float(r.montant_tva),
        "montant_total": float(r.montant_total),
        "montant_acompte": round(float(r.montant_total) * TAUX_ACOMPTE, 2),
        "date_creation": r.date_creation,
        "date_validation": r.date_validation,
        "motif_annulation": r.motif_annulation,
        "espaces": [{"id_espace": e.id_espace, "nom": e.nom, "type": e.type} for e in r.espaces],
    }


def _requete_reservation():
    """SELECT de base avec chargement des relations en une seule passe (pas de N+1)."""
    return select(Reservation).options(
        selectinload(Reservation.espaces),
        selectinload(Reservation.client),
        selectinload(Reservation.gestionnaire),
    )


def _reservation_ou_404(session: Session, id_reservation: int) -> Reservation:
    reservation = session.scalar(_requete_reservation().where(Reservation.id_reservation == id_reservation))
    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")
    return reservation


def _charger_espaces_verifies(session: Session, ids_espaces: list[int], type_location: str) -> list[Espace]:
    """
    Charge (et verrouille) les espaces demandés, puis vérifie :
    existence, disponibilité et présence du tarif correspondant au type de location.
    Le verrou sérialise les réservations concurrentes sur les mêmes espaces.
    """
    espaces = session.scalars(
        select(Espace).where(Espace.id_espace.in_(ids_espaces)).order_by(Espace.id_espace).with_for_update()
    ).all()

    if len(espaces) != len(set(ids_espaces)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Un ou plusieurs espaces demandés sont introuvables"
        )

    indisponibles = [e.nom for e in espaces if not e.disponible]
    if indisponibles:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=f"Espace(s) indisponible(s) : {', '.join(indisponibles)}"
        )

    if type_location == "mois":
        sans = [e.nom for e in espaces if e.prix_mois is None]
        if sans:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Location au mois non disponible pour : {', '.join(sans)}",
            )
    if type_location == "demi_journee":
        sans = [e.nom for e in espaces if e.prix_demi_journee is None]
        if sans:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Demi-journée non disponible pour : {', '.join(sans)}",
            )
    return list(espaces)


def _calculer_montant(espaces: list[Espace], type_location: str, date_debut: date, date_fin: date) -> float:
    """Montant HT (les prix des espaces sont hors taxes)."""
    duree = _calculer_duree(date_debut, date_fin, type_location)
    colonne = {"demi_journee": "prix_demi_journee", "journee": "prix_jour", "mois": "prix_mois"}[type_location]
    return sum(float(getattr(e, colonne)) for e in espaces) * duree


def _noms_espaces_en_conflit(
    session: Session,
    ids_espaces: list[int],
    date_debut: date,
    date_fin: date,
    heure_debut: time,
    heure_fin: time,
    statuts: tuple[str, ...],
    exclure_reservation: Optional[int] = None,
) -> list[str]:
    """
    Noms des espaces déjà pris sur une période ET un horaire qui chevauchent la demande.
    Deux intervalles se chevauchent si : debut_A <= fin_B ET debut_B <= fin_A (dates),
    et de même pour les heures (matin 09-13 et après-midi 14-18 ne se chevauchent pas).
    """
    requete = (
        select(Espace.nom)
        .join(reservations_espaces, reservations_espaces.c.id_espace == Espace.id_espace)
        .join(Reservation, Reservation.id_reservation == reservations_espaces.c.id_reservation)
        .where(
            Espace.id_espace.in_(ids_espaces),
            Reservation.statut.in_(statuts),
            Reservation.date_debut <= date_fin,
            Reservation.date_fin >= date_debut,
            Reservation.heure_debut < heure_fin,
            Reservation.heure_fin > heure_debut,
        )
        .distinct()
    )
    if exclure_reservation is not None:
        requete = requete.where(Reservation.id_reservation != exclure_reservation)
    return list(session.scalars(requete).all())


def _champs_location(espaces: list[Espace], donnees) -> dict:
    """Créneau, horaires et montants (HT, TVA, TTC) d'une réservation, calculés côté serveur."""
    creneau = donnees.creneau if donnees.type_location == "demi_journee" else None
    heure_debut, heure_fin = horaires(donnees.type_location, creneau)
    ht, tva, ttc = calculer_ttc(_calculer_montant(espaces, donnees.type_location, donnees.date_debut, donnees.date_fin))
    return {
        "type_location": donnees.type_location, "creneau": creneau,
        "heure_debut": heure_debut, "heure_fin": heure_fin,
        "montant_ht": ht, "montant_tva": tva, "montant_total": ttc,
    }


def _lever_si_conflit(noms: list[str], message: str) -> None:
    if noms:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"{message} : {', '.join(noms)}")


# =====================================================================
# Création (client)
# =====================================================================
@router.post("", response_model=ReservationReponse, status_code=status.HTTP_201_CREATED)
def creer_reservation(
    donnees: ReservationCreation,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """
    Le client soumet une demande de réservation (statut 'en_attente').
    Le montant total est calculé automatiquement.
    """
    espaces = _charger_espaces_verifies(session, donnees.ids_espaces, donnees.type_location)

    champs = _champs_location(espaces, donnees)
    _lever_si_conflit(
        _noms_espaces_en_conflit(
            session, donnees.ids_espaces, donnees.date_debut, donnees.date_fin,
            champs["heure_debut"], champs["heure_fin"], ("en_attente", "validee", "confirmee"),
        ),
        "Espace(s) déjà réservé(s) sur ce créneau",
    )

    reservation = Reservation(
        id_client=utilisateur.id_utilisateur,
        date_debut=donnees.date_debut,
        date_fin=donnees.date_fin,
        statut="en_attente",
        espaces=espaces,
        **champs,
    )
    session.add(reservation)
    session.commit()
    return _vers_reponse(_reservation_ou_404(session, reservation.id_reservation))


@router.post(
    "/comptoir",
    response_model=ReservationReponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def creer_reservation_comptoir(
    donnees: ReservationComptoir,
    gestionnaire: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """
    Le gestionnaire crée une réservation au comptoir.
    Soit pour un client existant (id_client), soit pour un client de passage (nom + téléphone).
    La réservation est directement 'validee' (le gestionnaire la saisit en personne).
    """
    espaces = _charger_espaces_verifies(session, donnees.ids_espaces, donnees.type_location)

    if donnees.id_client is not None and session.get(Utilisateur, donnees.id_client) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")

    # Au comptoir, on ne bloque que sur les réservations déjà validées
    champs = _champs_location(espaces, donnees)
    _lever_si_conflit(
        _noms_espaces_en_conflit(
            session, donnees.ids_espaces, donnees.date_debut, donnees.date_fin,
            champs["heure_debut"], champs["heure_fin"], ("validee", "confirmee"),
        ),
        "Espace(s) déjà réservé(s) sur ce créneau",
    )

    reservation = Reservation(
        id_client=donnees.id_client,
        client_nom=donnees.client_nom,
        client_telephone=donnees.client_telephone,
        id_gestionnaire=gestionnaire.id_utilisateur,
        date_debut=donnees.date_debut,
        date_fin=donnees.date_fin,
        statut="validee",
        date_validation=datetime.now(),
        espaces=espaces,
        **champs,
    )
    session.add(reservation)
    session.commit()
    return _vers_reponse(_reservation_ou_404(session, reservation.id_reservation))


# =====================================================================
# Lecture
# =====================================================================
@router.get("/devis", response_model=Devis)
def calculer_devis(
    ids_espaces: list[int] = Query(..., min_length=1),
    type_location: Literal["demi_journee", "journee", "mois"] = Query(...),
    date_debut: date = Query(...),
    date_fin: date = Query(...),
    creneau: Optional[Literal["matin", "apres_midi"]] = Query(None),
    session: Session = Depends(obtenir_session),
):
    """Prix HT, TVA (18 %) et TTC d'une location, sans rien enregistrer (aperçu avant de réserver)."""
    if date_fin < date_debut:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "La date de fin doit être après la date de début")
    if type_location == "demi_journee" and creneau is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Précisez le créneau : matin ou apres_midi")
    espaces = list(session.scalars(select(Espace).where(Espace.id_espace.in_(ids_espaces))).all())
    if len(espaces) != len(set(ids_espaces)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Un ou plusieurs espaces demandés sont introuvables")
    colonne = {"demi_journee": "prix_demi_journee", "journee": "prix_jour", "mois": "prix_mois"}[type_location]
    if any(getattr(e, colonne) is None for e in espaces):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Ce type de location n'est pas proposé pour tous les espaces")

    creneau = creneau if type_location == "demi_journee" else None
    h_debut, h_fin = horaires(type_location, creneau)
    ht, tva, ttc = calculer_ttc(_calculer_montant(espaces, type_location, date_debut, date_fin))
    return Devis(
        type_location=type_location, creneau=creneau, heure_debut=h_debut, heure_fin=h_fin,
        nb_unites=_calculer_duree(date_debut, date_fin, type_location),
        montant_ht=ht, taux_tva=float(TAUX_TVA), montant_tva=tva, montant_ttc=ttc,
        montant_acompte=round(ttc * TAUX_ACOMPTE, 2),
    )


@router.get("", response_model=list[ReservationReponse])
def lister_reservations(
    statut: Optional[str] = Query(None, description="Filtrer par statut"),
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """
    Liste les réservations.
    - Un client ne voit que SES réservations.
    - Gestionnaire / admin voient toutes les réservations.
    """
    requete = _requete_reservation().order_by(Reservation.date_creation.desc())
    if utilisateur.role == "client":
        requete = requete.where(Reservation.id_client == utilisateur.id_utilisateur)
    if statut is not None:
        requete = requete.where(Reservation.statut == statut)

    return [_vers_reponse(r) for r in session.scalars(requete).all()]


@router.get("/{id_reservation}", response_model=ReservationReponse)
def obtenir_reservation(
    id_reservation: int,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """Détail d'une réservation (le client ne peut voir que les siennes)."""
    reservation = _reservation_ou_404(session, id_reservation)

    if utilisateur.role == "client" and reservation.id_client != utilisateur.id_utilisateur:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous ne pouvez consulter que vos propres réservations",
        )
    return _vers_reponse(reservation)


# =====================================================================
# Validation / annulation (gestionnaire)
# =====================================================================
@router.put(
    "/{id_reservation}/valider",
    response_model=ReservationReponse,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def valider_reservation(
    id_reservation: int,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """Le gestionnaire valide une réservation en attente."""
    reservation = _reservation_ou_404(session, id_reservation)
    if reservation.statut != "en_attente":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Seule une réservation 'en_attente' peut être validée (statut actuel : {reservation.statut})",
        )

    # Re-vérification au moment de la validation : on ne bloque que sur des réservations DÉJÀ validées
    ids_espaces = [e.id_espace for e in reservation.espaces]
    session.scalars(select(Espace).where(Espace.id_espace.in_(ids_espaces)).with_for_update()).all()
    _lever_si_conflit(
        _noms_espaces_en_conflit(
            session, ids_espaces, reservation.date_debut, reservation.date_fin,
            reservation.heure_debut, reservation.heure_fin, ("validee", "confirmee"),
            exclure_reservation=id_reservation,
        ),
        "Impossible de valider : espace(s) déjà réservé(s)",
    )

    reservation.statut = "validee"
    reservation.id_gestionnaire = utilisateur.id_utilisateur
    reservation.date_validation = datetime.now()
    session.flush()
    confirmer_si_acompte_verse(session, reservation)  # acompte déjà vérifié avant la validation
    session.commit()
    return _vers_reponse(_reservation_ou_404(session, id_reservation))


@router.put("/{id_reservation}/annuler", response_model=ReservationReponse)
def annuler_reservation(
    id_reservation: int,
    decision: ReservationDecision,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """
    Annule une réservation.
    - Le client peut annuler SA réservation si elle est encore 'en_attente'.
    - Le gestionnaire/admin peut annuler n'importe quelle réservation non terminée.
    """
    reservation = _reservation_ou_404(session, id_reservation)

    if utilisateur.role == "client":
        if reservation.id_client != utilisateur.id_utilisateur:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Ce n'est pas votre réservation")
        if reservation.statut != "en_attente":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Vous ne pouvez annuler qu'une réservation en attente. Contactez le gestionnaire.",
            )

    if reservation.statut in ("annulee", "terminee"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Réservation déjà {reservation.statut}")

    reservation.statut = "annulee"
    reservation.motif_annulation = decision.motif_annulation
    session.commit()
    return _vers_reponse(_reservation_ou_404(session, id_reservation))
