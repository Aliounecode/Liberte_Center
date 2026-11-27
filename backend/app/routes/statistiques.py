from fastapi import APIRouter, Depends
from app.base_de_donnees import obtenir_connexion
from app.securite import exiger_roles
from datetime import date as date_type


router = APIRouter(prefix="/statistiques", tags=["Statistiques"])


@router.get(
    "/produits",
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def stats_produits(conn=Depends(obtenir_connexion)):
    """
    Aide à la décision STOCKS : quels produits se vendent le plus / le moins.
    """
    with conn.cursor() as cur:
        # Top produits par quantité vendue (commandes non annulées)
        cur.execute(
            """
            SELECT p.nom,
                   p.categorie,
                   COALESCE(SUM(cp.quantite), 0) AS quantite_vendue,
                   COALESCE(SUM(cp.quantite * cp.prix_unitaire), 0) AS chiffre_affaires
            FROM produits_menu p
            LEFT JOIN commande_produits cp ON cp.id_produit = p.id_produit
            LEFT JOIN commandes c ON c.id_commande = cp.id_commande AND c.statut != 'annulee'
            GROUP BY p.id_produit, p.nom, p.categorie
            ORDER BY quantite_vendue DESC
            """
        )
        produits = cur.fetchall()

    return {
        "produits": [
            {
                "nom": r["nom"],
                "categorie": r["categorie"],
                "quantite_vendue": int(r["quantite_vendue"]),
                "chiffre_affaires": float(r["chiffre_affaires"]),
            }
            for r in produits
        ]
    }


@router.get(
    "/espaces",
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def stats_espaces(conn=Depends(obtenir_connexion)):
    """
    Aide à la décision TARIFICATION : quels espaces et quels types de location marchent le mieux.
    """
    with conn.cursor() as cur:
        # Espaces les plus réservés (réservations non annulées)
        cur.execute(
            """
            SELECT e.nom,
                   COUNT(re.id_reservation) AS nb_reservations,
                   COALESCE(SUM(r.montant_total), 0) AS revenus
            FROM espaces e
            LEFT JOIN reservations_espaces re ON re.id_espace = e.id_espace
            LEFT JOIN reservations r ON r.id_reservation = re.id_reservation AND r.statut != 'annulee'
            GROUP BY e.id_espace, e.nom
            ORDER BY nb_reservations DESC
            """
        )
        espaces = cur.fetchall()

        # Répartition par type de location
        cur.execute(
            """
            SELECT type_location, COUNT(*) AS nombre
            FROM reservations
            WHERE statut != 'annulee'
            GROUP BY type_location
            """
        )
        types = cur.fetchall()

    return {
        "espaces": [
            {"nom": r["nom"], "nb_reservations": int(r["nb_reservations"]), "revenus": float(r["revenus"])}
            for r in espaces
        ],
        "types_location": [
            {"type": r["type_location"], "nombre": int(r["nombre"])}
            for r in types
        ],
    }


@router.get(
    "/activite",
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def stats_activite(conn=Depends(obtenir_connexion)):
    """
    Aide à la décision PERSONNEL : à quels moments l'activité est la plus forte.
    """
    with conn.cursor() as cur:
        # Réservations par jour de la semaine (0=dimanche ... 6=samedi)
        cur.execute(
            """
            SELECT EXTRACT(DOW FROM date_creation)::int AS jour,
                   COUNT(*) AS nombre
            FROM reservations
            WHERE statut != 'annulee'
            GROUP BY jour
            ORDER BY jour
            """
        )
        resa_jours = cur.fetchall()

        # Commandes du café par jour de la semaine
        cur.execute(
            """
            SELECT EXTRACT(DOW FROM date_commande)::int AS jour,
                   COUNT(*) AS nombre
            FROM commandes
            WHERE statut != 'annulee'
            GROUP BY jour
            ORDER BY jour
            """
        )
        cmd_jours = cur.fetchall()

    return {
        "reservations_par_jour": [
            {"jour": int(r["jour"]), "nombre": int(r["nombre"])} for r in resa_jours
        ],
        "commandes_par_jour": [
            {"jour": int(r["jour"]), "nombre": int(r["nombre"])} for r in cmd_jours
        ],
    }

@router.get(
    "/activite-jour",
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def activite_jour(
    jour: date_type,
    conn=Depends(obtenir_connexion),
):
    """
    Rapport d'activité pour une date donnée : réservations créées et paiements encaissés ce jour.
    """
    with conn.cursor() as cur:
        # Réservations créées ce jour
        cur.execute(
            """
            SELECT r.id_reservation, r.statut, r.montant_total, r.type_location,
                   r.client_nom, r.date_creation,
                   (cli.prenom || ' ' || cli.nom) AS client_compte_nom
            FROM reservations r
            LEFT JOIN utilisateurs cli ON cli.id_utilisateur = r.id_client
            WHERE DATE(r.date_creation) = %s
            ORDER BY r.date_creation DESC
            """,
            (jour,),
        )
        reservations = cur.fetchall()

        # Paiements encaissés ce jour
        cur.execute(
            """
            SELECT p.id_paiement, p.montant, p.mode_paiement, p.type_paiement,
                   p.date_paiement, p.id_reservation
            FROM paiements p
            WHERE DATE(p.date_paiement) = %s AND p.statut = 'confirme'
            ORDER BY p.date_paiement DESC
            """,
            (jour,),
        )
        paiements = cur.fetchall()

    # Calculs de synthèse
    total_encaisse = sum(float(p["montant"]) for p in paiements)
    nb_reservations = len(reservations)

    return {
        "date": jour.isoformat(),
        "synthese": {
            "nb_reservations": nb_reservations,
            "nb_paiements": len(paiements),
            "total_encaisse": total_encaisse,
        },
        "reservations": [
            {
                "id_reservation": r["id_reservation"],
                "statut": r["statut"],
                "montant_total": float(r["montant_total"]),
                "type_location": r["type_location"],
                "client": r["client_nom"] or r["client_compte_nom"] or f"Client #{r['id_reservation']}",
                "heure": r["date_creation"].strftime("%H:%M") if r["date_creation"] else "",
            }
            for r in reservations
        ],
        "paiements": [
            {
                "id_paiement": p["id_paiement"],
                "montant": float(p["montant"]),
                "mode_paiement": p["mode_paiement"],
                "type_paiement": p["type_paiement"],
                "id_reservation": p["id_reservation"],
                "heure": p["date_paiement"].strftime("%H:%M") if p["date_paiement"] else "",
            }
            for p in paiements
        ],
    }