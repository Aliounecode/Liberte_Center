"""
Routes du tableau de bord (statistiques et indicateurs clés).
Réservé au gestionnaire et à l'admin.

Agrège les données des autres modules pour donner une vue d'ensemble :
- Coworking : espaces, réservations, revenus.
- Restaurant : commandes et chiffre d'affaires du jour.
"""
from fastapi import APIRouter, Depends, Query

from app.base_de_donnees import obtenir_connexion
from app.securite import exiger_roles
from app.schemas.dashboard import (
    StatistiquesGenerales,
    RepartitionStatut,
    RevenuParJour,
    TopProduit,
)

router = APIRouter(prefix="/dashboard", tags=["Tableau de bord"])


@router.get(
    "/statistiques",
    response_model=StatistiquesGenerales,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def statistiques_generales(conn=Depends(obtenir_connexion)):
    """Vue d'ensemble : les KPIs principaux pour les cartes du tableau de bord."""
    with conn.cursor() as cur:
        # --- Coworking ---
        cur.execute("SELECT COUNT(*) AS n FROM espaces")
        total_espaces = cur.fetchone()["n"]

        cur.execute("SELECT COUNT(*) AS n FROM espaces WHERE disponible = TRUE")
        espaces_disponibles = cur.fetchone()["n"]

        cur.execute("SELECT COUNT(*) AS n FROM reservations WHERE statut = 'en_attente'")
        reservations_en_attente = cur.fetchone()["n"]

        cur.execute("SELECT COUNT(*) AS n FROM reservations WHERE statut = 'validee'")
        reservations_validees = cur.fetchone()["n"]

        # Revenus des réservations = paiements confirmés
        cur.execute(
            """
            SELECT COALESCE(SUM(p.montant), 0) AS total
            FROM paiements p
            WHERE p.statut = 'confirme'
            """
        )
        revenus_reservations = float(cur.fetchone()["total"])

        # --- Restaurant (aujourd'hui) ---
        cur.execute(
            """
            SELECT COUNT(*) AS n
            FROM commandes
            WHERE DATE(date_commande) = CURRENT_DATE AND statut <> 'annulee'
            """
        )
        commandes_du_jour = cur.fetchone()["n"]

        cur.execute(
            """
            SELECT COALESCE(SUM(montant_total), 0) AS total
            FROM commandes
            WHERE DATE(date_commande) = CURRENT_DATE AND statut <> 'annulee'
            """
        )
        revenus_restaurant_du_jour = float(cur.fetchone()["total"])

        # --- Utilisateurs ---
        cur.execute("SELECT COUNT(*) AS n FROM utilisateurs WHERE role = 'client'")
        total_clients = cur.fetchone()["n"]

    return StatistiquesGenerales(
        total_espaces=total_espaces,
        espaces_disponibles=espaces_disponibles,
        reservations_en_attente=reservations_en_attente,
        reservations_validees=reservations_validees,
        revenus_reservations=revenus_reservations,
        commandes_du_jour=commandes_du_jour,
        revenus_restaurant_du_jour=revenus_restaurant_du_jour,
        total_clients=total_clients,
    )


@router.get(
    "/reservations-par-statut",
    response_model=list[RepartitionStatut],
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def reservations_par_statut(conn=Depends(obtenir_connexion)):
    """Répartition des réservations par statut (pour un graphique en camembert)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT statut, COUNT(*) AS nombre
            FROM reservations
            GROUP BY statut
            ORDER BY nombre DESC
            """
        )
        return [{"statut": r["statut"], "nombre": r["nombre"]} for r in cur.fetchall()]


@router.get(
    "/revenus-restaurant",
    response_model=list[RevenuParJour],
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def revenus_restaurant(
    jours: int = Query(7, ge=1, le=90, description="Nombre de jours à analyser"),
    conn=Depends(obtenir_connexion),
):
    """Évolution du chiffre d'affaires du restaurant sur les N derniers jours."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT TO_CHAR(DATE(date_commande), 'YYYY-MM-DD') AS jour,
                   COALESCE(SUM(montant_total), 0) AS montant
            FROM commandes
            WHERE statut <> 'annulee'
              AND date_commande >= CURRENT_DATE - %s::INTEGER
            GROUP BY DATE(date_commande)
            ORDER BY jour
            """,
            (jours,),
        )
        return [{"jour": r["jour"], "montant": float(r["montant"])} for r in cur.fetchall()]


@router.get(
    "/top-produits",
    response_model=list[TopProduit],
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def top_produits(
    limite: int = Query(5, ge=1, le=20, description="Nombre de produits à retourner"),
    conn=Depends(obtenir_connexion),
):
    """Produits les plus vendus du restaurant (par quantité)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT p.nom,
                   SUM(cp.quantite) AS quantite_vendue,
                   SUM(cp.quantite * cp.prix_unitaire) AS revenu
            FROM commande_produits cp
            JOIN produits_menu p ON p.id_produit = cp.id_produit
            JOIN commandes c ON c.id_commande = cp.id_commande
            WHERE c.statut <> 'annulee'
            GROUP BY p.nom
            ORDER BY quantite_vendue DESC
            LIMIT %s
            """,
            (limite,),
        )
        return [
            {"nom": r["nom"], "quantite_vendue": int(r["quantite_vendue"]), "revenu": float(r["revenu"])}
            for r in cur.fetchall()
        ]