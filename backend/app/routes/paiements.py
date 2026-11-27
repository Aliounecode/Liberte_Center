"""
Routes de gestion des paiements.

Logique métier :
- Seul le gestionnaire (ou admin) enregistre les paiements reçus.
- L'acompte (60 %) peut être versé dès la création (réservation 'en_attente').
- Le solde se paie après validation (réservation 'validee').
- La somme des paiements confirmés ne peut jamais dépasser le montant total.
"""
from fastapi import APIRouter, Depends, HTTPException, status

from app.base_de_donnees import obtenir_connexion
from app.securite import utilisateur_courant, exiger_roles
from app.schemas.paiement import PaiementCreation, PaiementReponse, EtatFinancier
from app.fidelite import calculer_points

router = APIRouter(prefix="/paiements", tags=["Paiements"])

TAUX_ACOMPTE = 0.60


def _etat_financier(conn, id_reservation: int) -> dict:
    """Calcule l'état financier complet d'une réservation."""
    with conn.cursor() as cur:
        cur.execute("SELECT montant_total FROM reservations WHERE id_reservation = %s", (id_reservation,))
        reservation = cur.fetchone()
        if reservation is None:
            return None

        cur.execute(
            "SELECT * FROM paiements WHERE id_reservation = %s ORDER BY date_paiement",
            (id_reservation,),
        )
        paiements = cur.fetchall()

    montant_total = float(reservation["montant_total"])
    montant_paye = sum(
        float(p["montant"]) for p in paiements if p["statut"] == "confirme"
    )
    montant_acompte = round(montant_total * TAUX_ACOMPTE, 2)
    montant_restant = round(montant_total - montant_paye, 2)

    return {
        "id_reservation": id_reservation,
        "montant_total": montant_total,
        "montant_acompte_attendu": montant_acompte,
        "montant_paye": round(montant_paye, 2),
        "montant_restant": montant_restant,
        "est_solde": montant_restant <= 0,
        "acompte_verse": montant_paye >= montant_acompte,
        "paiements": paiements,
    }


def _attribuer_points_si_solde(conn, id_reservation: int, id_client):
    """
    Si la réservation est maintenant entièrement payée ET qu'elle a un client
    avec compte, on attribue les points de fidélité (une seule fois).
    """
    # Client de passage (pas de compte) -> pas de points
    if id_client is None:
        return

    # Recalculer l'état financier après le paiement
    etat = _etat_financier(conn, id_reservation)
    if not etat["est_solde"]:
        return  # pas encore soldée, on n'attribue rien

    with conn.cursor() as cur:
        # Vérifier qu'on n'a pas DÉJÀ attribué les points pour cette réservation
        cur.execute(
            "SELECT 1 FROM points_historique WHERE id_reservation = %s LIMIT 1",
            (id_reservation,),
        )
        if cur.fetchone() is not None:
            return  # points déjà attribués, on ne double pas

        # Calculer les points sur le montant total de la réservation
        points = calculer_points(float(etat["montant_total"]))
        if points <= 0:
            return

        # Ajouter au total du client
        cur.execute(
            "UPDATE utilisateurs SET points_fidelite = points_fidelite + %s WHERE id_utilisateur = %s",
            (points, id_client),
        )
        # Tracer dans l'historique
        cur.execute(
            """
            INSERT INTO points_historique (id_client, id_reservation, points, motif)
            VALUES (%s, %s, %s, %s)
            """,
            (id_client, id_reservation, points, f"Réservation #{id_reservation} soldée"),
        )
        conn.commit()


@router.post(
    "",
    response_model=PaiementReponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def enregistrer_paiement(donnees: PaiementCreation, conn=Depends(obtenir_connexion)):
    """Le gestionnaire enregistre un paiement reçu (statut 'confirme')."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT statut, montant_total, id_client FROM reservations WHERE id_reservation = %s",
            (donnees.id_reservation,),
        )
        reservation = cur.fetchone()

    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")

    statut_resa = reservation["statut"]
    if statut_resa in ("annulee", "terminee"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Impossible d'enregistrer un paiement sur une réservation {statut_resa}",
        )

    # Règle : le solde ne peut être payé qu'après validation
    if donnees.type_paiement == "solde" and statut_resa != "validee":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Le solde ne peut être réglé qu'après validation de la réservation",
        )

    # Vérifier que le total payé ne dépasse pas le montant de la réservation
    etat = _etat_financier(conn, donnees.id_reservation)
    if donnees.montant > etat["montant_restant"] + 0.01:  # tolérance arrondi
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Montant trop élevé. Restant à payer : {etat['montant_restant']:.0f} FCFA"
            ),
        )

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO paiements (id_reservation, montant, mode_paiement, type_paiement, statut, reference)
            VALUES (%s, %s, %s, %s, 'confirme', %s)
            RETURNING *
            """,
            (
                donnees.id_reservation, donnees.montant, donnees.mode_paiement,
                donnees.type_paiement, donnees.reference,
            ),
        )
        paiement = cur.fetchone()
        conn.commit()

    # --- FIDÉLITÉ : attribuer des points si la réservation devient soldée ---
    _attribuer_points_si_solde(conn, donnees.id_reservation, reservation["id_client"])

    return paiement


@router.get("/reservation/{id_reservation}", response_model=EtatFinancier)
def etat_financier_reservation(
    id_reservation: int,
    utilisateur: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """
    État financier d'une réservation : total, payé, restant, statut.
    Le client ne peut consulter que ses propres réservations.
    """
    with conn.cursor() as cur:
        cur.execute("SELECT id_client FROM reservations WHERE id_reservation = %s", (id_reservation,))
        reservation = cur.fetchone()

    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")

    if utilisateur["role"] == "client" and reservation["id_client"] != utilisateur["id_utilisateur"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous ne pouvez consulter que vos propres réservations",
        )

    return _etat_financier(conn, id_reservation)


@router.get(
    "",
    response_model=list[PaiementReponse],
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def lister_paiements(conn=Depends(obtenir_connexion)):
    """Liste tous les paiements (gestionnaire / admin)."""
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM paiements ORDER BY date_paiement DESC")
        return cur.fetchall()