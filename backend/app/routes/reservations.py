"""
Routes de gestion des réservations d'espaces.

Logique métier :
- Le client crée une réservation (statut 'en_attente').
- Le montant est calculé automatiquement : prix × durée × nombre d'espaces.
- L'acompte représente 60 % du montant total.
- Le gestionnaire valide ('validee') ou annule ('annulee') la réservation.
- Avant validation, on vérifie qu'aucun espace n'est déjà réservé sur la période.
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.base_de_donnees import obtenir_connexion
from app.securite import utilisateur_courant, exiger_roles
from app.schemas.reservation import (
    ReservationCreation,
    ReservationComptoir,
    ReservationDecision,
    ReservationReponse,
)

router = APIRouter(prefix="/reservations", tags=["Réservations"])

TAUX_ACOMPTE = 0.60


# =====================================================================
# Fonctions utilitaires
# =====================================================================
def _calculer_duree(date_debut, date_fin, type_location: str) -> int:
    """Nombre d'unités facturées. Pour demi-journée et journée, on compte les jours."""
    nb_jours = (date_fin - date_debut).days + 1  # inclusif
    if type_location == "mois":
        return max(round(nb_jours / 30), 1)
    # demi_journee et journee comptent en jours
    return max(nb_jours, 1)


def _charger_reservation_complete(conn, id_reservation: int) -> Optional[dict]:
    """Charge une réservation avec ses espaces et l'acompte calculé."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT r.*,
                   (cli.prenom || ' ' || cli.nom) AS client_compte_nom,
                   (gest.prenom || ' ' || gest.nom) AS gestionnaire_nom
            FROM reservations r
            LEFT JOIN utilisateurs cli ON cli.id_utilisateur = r.id_client
            LEFT JOIN utilisateurs gest ON gest.id_utilisateur = r.id_gestionnaire
            WHERE r.id_reservation = %s
            """,
            (id_reservation,),
        )
        reservation = cur.fetchone()
        if reservation is None:
            return None

        cur.execute(
            """
            SELECT e.id_espace, e.nom, e.type
            FROM espaces e
            JOIN reservations_espaces re ON re.id_espace = e.id_espace
            WHERE re.id_reservation = %s
            ORDER BY e.nom
            """,
            (id_reservation,),
        )
        espaces = cur.fetchall()

    reservation["espaces"] = espaces
    reservation["montant_acompte"] = round(float(reservation["montant_total"]) * TAUX_ACOMPTE, 2)
    return reservation


def _espaces_en_conflit(conn, ids_espaces: list[int], date_debut, date_fin,
                        id_reservation_exclue: Optional[int] = None) -> list[str]:
    """
    Retourne les noms des espaces déjà réservés (statut validee ou en_attente)
    sur une période qui chevauche [date_debut, date_fin].
    Deux périodes se chevauchent si : debut_A <= fin_B ET debut_B <= fin_A.
    """
    requete = """
        SELECT DISTINCT e.nom
        FROM reservations r
        JOIN reservations_espaces re ON re.id_reservation = r.id_reservation
        JOIN espaces e ON e.id_espace = re.id_espace
        WHERE re.id_espace = ANY(%s)
          AND r.statut IN ('en_attente', 'validee')
          AND r.date_debut <= %s
          AND %s <= r.date_fin
    """
    parametres = [ids_espaces, date_fin, date_debut]
    if id_reservation_exclue is not None:
        requete += " AND r.id_reservation <> %s"
        parametres.append(id_reservation_exclue)

    with conn.cursor() as cur:
        cur.execute(requete, parametres)
        return [ligne["nom"] for ligne in cur.fetchall()]


# =====================================================================
# Création (client)
# =====================================================================
@router.post("", response_model=ReservationReponse, status_code=status.HTTP_201_CREATED)
def creer_reservation(
    donnees: ReservationCreation,
    utilisateur: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """
    Le client soumet une demande de réservation (statut 'en_attente').
    Le montant total est calculé automatiquement.
    """
    # Vérifier que tous les espaces existent et sont disponibles
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id_espace, nom, prix_jour, prix_demi_journee, prix_mois, disponible FROM espaces WHERE id_espace = ANY(%s)",
            (donnees.ids_espaces,),
        )
        espaces = cur.fetchall()

    if len(espaces) != len(set(donnees.ids_espaces)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Un ou plusieurs espaces demandés sont introuvables",
        )

    indisponibles = [e["nom"] for e in espaces if not e["disponible"]]
    if indisponibles:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Espace(s) indisponible(s) : {', '.join(indisponibles)}",
        )

    # Vérifier que prix_mois existe si location mensuelle
    if donnees.type_location == "mois":
        sans_prix_mois = [e["nom"] for e in espaces if e["prix_mois"] is None]
        if sans_prix_mois:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Location au mois non disponible pour : {', '.join(sans_prix_mois)}",
            )
        
    # Vérifier que prix_demi_journee existe si demi-journée
    if donnees.type_location == "demi_journee":
        sans_prix_demi = [e["nom"] for e in espaces if e["prix_demi_journee"] is None]
        if sans_prix_demi:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Demi-journée non disponible pour : {', '.join(sans_prix_demi)}",
            )

    # Vérifier les conflits de dates
    conflits = _espaces_en_conflit(conn, donnees.ids_espaces, donnees.date_debut, donnees.date_fin)
    if conflits:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Espace(s) déjà réservé(s) sur cette période : {', '.join(conflits)}",
        )


    # Calculer le montant total selon le type de location
    duree = _calculer_duree(donnees.date_debut, donnees.date_fin, donnees.type_location)
    if donnees.type_location == "demi_journee":
        montant_total = sum(float(e["prix_demi_journee"]) for e in espaces) * duree
    elif donnees.type_location == "journee":
        montant_total = sum(float(e["prix_jour"]) for e in espaces) * duree
    else:  # mois
        montant_total = sum(float(e["prix_mois"]) for e in espaces) * duree

    # Insérer la réservation + les liens espaces (transaction)
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO reservations (id_client, date_debut, date_fin, type_location, statut, montant_total)
            VALUES (%s, %s, %s, %s, 'en_attente', %s)
            RETURNING id_reservation
            """,
            (
                utilisateur["id_utilisateur"], donnees.date_debut, donnees.date_fin,
                donnees.type_location, montant_total,
            ),
        )
        id_reservation = cur.fetchone()["id_reservation"]

        for id_espace in donnees.ids_espaces:
            cur.execute(
                "INSERT INTO reservations_espaces (id_reservation, id_espace) VALUES (%s, %s)",
                (id_reservation, id_espace),
            )
        conn.commit()

    return _charger_reservation_complete(conn, id_reservation)


@router.post(
    "/comptoir",
    response_model=ReservationReponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def creer_reservation_comptoir(
    donnees: ReservationComptoir,
    gestionnaire: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """
    Le gestionnaire crée une réservation au comptoir.
    Soit pour un client existant (id_client), soit pour un client de passage (nom + téléphone).
    La réservation est directement 'validee' (le gestionnaire la saisit en personne).
    """
    # Récupérer les espaces
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id_espace, nom, prix_jour, prix_demi_journee, prix_mois, disponible FROM espaces WHERE id_espace = ANY(%s)",
            (donnees.ids_espaces,),
        )
        espaces = cur.fetchall()

    if len(espaces) != len(set(donnees.ids_espaces)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Un ou plusieurs espaces introuvables")

    indisponibles = [e["nom"] for e in espaces if not e["disponible"]]
    if indisponibles:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Espace(s) indisponible(s) : {', '.join(indisponibles)}")

    # Vérifier le client existant si fourni
    if donnees.id_client is not None:
        with conn.cursor() as cur:
            cur.execute("SELECT id_utilisateur FROM utilisateurs WHERE id_utilisateur = %s", (donnees.id_client,))
            if cur.fetchone() is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")

    # Vérifications de prix selon le type
    if donnees.type_location == "mois":
        sans = [e["nom"] for e in espaces if e["prix_mois"] is None]
        if sans:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Location au mois non disponible pour : {', '.join(sans)}")
    if donnees.type_location == "demi_journee":
        sans = [e["nom"] for e in espaces if e["prix_demi_journee"] is None]
        if sans:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Demi-journée non disponible pour : {', '.join(sans)}")

    # Vérifier les conflits (uniquement contre les réservations validées)
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT e.nom
            FROM reservations r
            JOIN reservations_espaces re ON re.id_reservation = r.id_reservation
            JOIN espaces e ON e.id_espace = re.id_espace
            WHERE re.id_espace = ANY(%s)
              AND r.statut = 'validee'
              AND r.date_debut <= %s AND %s <= r.date_fin
            """,
            (donnees.ids_espaces, donnees.date_fin, donnees.date_debut),
        )
        conflits = [l["nom"] for l in cur.fetchall()]
    if conflits:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Espace(s) déjà réservé(s) sur cette période : {', '.join(conflits)}")

    # Calculer le montant
    duree = _calculer_duree(donnees.date_debut, donnees.date_fin, donnees.type_location)
    if donnees.type_location == "demi_journee":
        montant_total = sum(float(e["prix_demi_journee"]) for e in espaces) * duree
    elif donnees.type_location == "journee":
        montant_total = sum(float(e["prix_jour"]) for e in espaces) * duree
    else:
        montant_total = sum(float(e["prix_mois"]) for e in espaces) * duree

    # Insérer la réservation (directement validée, par le gestionnaire)
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO reservations
                (id_client, client_nom, client_telephone, id_gestionnaire,
                 date_debut, date_fin, type_location, statut, montant_total, date_validation)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'validee', %s, CURRENT_TIMESTAMP)
            RETURNING id_reservation
            """,
            (
                donnees.id_client, donnees.client_nom, donnees.client_telephone,
                gestionnaire["id_utilisateur"], donnees.date_debut, donnees.date_fin,
                donnees.type_location, montant_total,
            ),
        )
        id_reservation = cur.fetchone()["id_reservation"]

        for id_espace in donnees.ids_espaces:
            cur.execute(
                "INSERT INTO reservations_espaces (id_reservation, id_espace) VALUES (%s, %s)",
                (id_reservation, id_espace),
            )
        conn.commit()

    return _charger_reservation_complete(conn, id_reservation)

# =====================================================================
# Lecture
# =====================================================================
@router.get("", response_model=list[ReservationReponse])
def lister_reservations(
    statut: Optional[str] = Query(None, description="Filtrer par statut"),
    utilisateur: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """
    Liste les réservations.
    - Un client ne voit que SES réservations.
    - Gestionnaire / admin voient toutes les réservations.
    """
    requete = "SELECT id_reservation FROM reservations WHERE 1=1"
    parametres = []

    if utilisateur["role"] == "client":
        requete += " AND id_client = %s"
        parametres.append(utilisateur["id_utilisateur"])

    if statut is not None:
        requete += " AND statut = %s"
        parametres.append(statut)

    requete += " ORDER BY date_creation DESC"

    with conn.cursor() as cur:
        cur.execute(requete, parametres)
        ids = [ligne["id_reservation"] for ligne in cur.fetchall()]

    return [_charger_reservation_complete(conn, id_r) for id_r in ids]


@router.get("/{id_reservation}", response_model=ReservationReponse)
def obtenir_reservation(
    id_reservation: int,
    utilisateur: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """Détail d'une réservation (le client ne peut voir que les siennes)."""
    reservation = _charger_reservation_complete(conn, id_reservation)
    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")

    if utilisateur["role"] == "client" and reservation["id_client"] != utilisateur["id_utilisateur"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous ne pouvez consulter que vos propres réservations",
        )
    return reservation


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
    utilisateur: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """Le gestionnaire valide une réservation en attente."""
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM reservations WHERE id_reservation = %s", (id_reservation,))
        reservation = cur.fetchone()

    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")
    if reservation["statut"] != "en_attente":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Seule une réservation 'en_attente' peut être validée (statut actuel : {reservation['statut']})",
        )

    # Re-vérifier les conflits au moment de la validation (sécurité)
    with conn.cursor() as cur:
        cur.execute("SELECT id_espace FROM reservations_espaces WHERE id_reservation = %s", (id_reservation,))
        ids_espaces = [ligne["id_espace"] for ligne in cur.fetchall()]

    conflits = _espaces_en_conflit(
        conn, ids_espaces, reservation["date_debut"], reservation["date_fin"],
        id_reservation_exclue=id_reservation,
    )
    # On ne bloque que sur des réservations DÉJÀ validées
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT e.nom
            FROM reservations r
            JOIN reservations_espaces re ON re.id_reservation = r.id_reservation
            JOIN espaces e ON e.id_espace = re.id_espace
            WHERE re.id_espace = ANY(%s)
              AND r.statut = 'validee'
              AND r.id_reservation <> %s
              AND r.date_debut <= %s AND %s <= r.date_fin
            """,
            (ids_espaces, id_reservation, reservation["date_fin"], reservation["date_debut"]),
        )
        conflits_valides = [ligne["nom"] for ligne in cur.fetchall()]

    if conflits_valides:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Impossible de valider : espace(s) déjà réservé(s) : {', '.join(conflits_valides)}",
        )

    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE reservations
            SET statut = 'validee', id_gestionnaire = %s, date_validation = CURRENT_TIMESTAMP
            WHERE id_reservation = %s
            """,
            (utilisateur["id_utilisateur"], id_reservation),
        )
        conn.commit()

    return _charger_reservation_complete(conn, id_reservation)


@router.put(
    "/{id_reservation}/annuler",
    response_model=ReservationReponse,
)
def annuler_reservation(
    id_reservation: int,
    decision: ReservationDecision,
    utilisateur: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """
    Annule une réservation.
    - Le client peut annuler SA réservation si elle est encore 'en_attente'.
    - Le gestionnaire/admin peut annuler n'importe quelle réservation non terminée.
    """
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM reservations WHERE id_reservation = %s", (id_reservation,))
        reservation = cur.fetchone()

    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Réservation introuvable")

    est_client = utilisateur["role"] == "client"
    if est_client:
        if reservation["id_client"] != utilisateur["id_utilisateur"]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Ce n'est pas votre réservation")
        if reservation["statut"] != "en_attente":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Vous ne pouvez annuler qu'une réservation en attente. Contactez le gestionnaire.",
            )

    if reservation["statut"] in ("annulee", "terminee"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Réservation déjà {reservation['statut']}",
        )

    with conn.cursor() as cur:
        cur.execute(
            "UPDATE reservations SET statut = 'annulee', motif_annulation = %s WHERE id_reservation = %s",
            (decision.motif_annulation, id_reservation),
        )
        conn.commit()

    return _charger_reservation_complete(conn, id_reservation)