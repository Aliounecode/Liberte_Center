"""
Routes du tableau de bord (statistiques et indicateurs clés).
Réservé au gestionnaire et à l'admin.

Agrège les données des autres modules pour donner une vue d'ensemble :
- Coworking : espaces, réservations, revenus.
- Restaurant : commandes et chiffre d'affaires du jour.
"""
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.modeles.commande import Commande, CommandeProduit
from app.modeles.espace import Espace
from app.modeles.paiement import Paiement
from app.modeles.produit_menu import ProduitMenu
from app.modeles.reservation import Reservation
from app.modeles.utilisateur import Utilisateur
from app.schemas.dashboard import RepartitionStatut, RevenuParJour, StatistiquesGenerales, TopProduit
from app.securite import exiger_roles

router = APIRouter(
    prefix="/dashboard",
    tags=["Tableau de bord"],
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)


def _compter(session: Session, modele, *conditions) -> int:
    return session.scalar(select(func.count()).select_from(modele).where(*conditions)) or 0


@router.get("/statistiques", response_model=StatistiquesGenerales)
def statistiques_generales(session: Session = Depends(obtenir_session)):
    """Vue d'ensemble : les KPIs principaux pour les cartes du tableau de bord."""
    aujourdhui = func.current_date()
    commandes_du_jour = (func.date(Commande.date_commande) == aujourdhui, Commande.statut != "annulee")

    revenus_reservations = session.scalar(
        select(func.coalesce(func.sum(Paiement.montant), 0)).where(Paiement.statut == "confirme")
    )
    revenus_restaurant = session.scalar(
        select(func.coalesce(func.sum(Commande.montant_total), 0)).where(*commandes_du_jour)
    )

    return StatistiquesGenerales(
        total_espaces=_compter(session, Espace),
        espaces_disponibles=_compter(session, Espace, Espace.disponible.is_(True)),
        reservations_en_attente=_compter(session, Reservation, Reservation.statut == "en_attente"),
        reservations_validees=_compter(session, Reservation, Reservation.statut == "validee"),
        reservations_confirmees=_compter(session, Reservation, Reservation.statut == "confirmee"),
        paiements_a_verifier=_compter(session, Paiement, Paiement.statut == "en_verification"),
        revenus_reservations=float(revenus_reservations),
        commandes_du_jour=_compter(session, Commande, *commandes_du_jour),
        revenus_restaurant_du_jour=float(revenus_restaurant),
        total_clients=_compter(session, Utilisateur, Utilisateur.role == "client"),
    )


@router.get("/reservations-par-statut", response_model=list[RepartitionStatut])
def reservations_par_statut(session: Session = Depends(obtenir_session)):
    """Répartition des réservations par statut (pour un graphique en camembert)."""
    nombre = func.count().label("nombre")
    lignes = session.execute(
        select(Reservation.statut, nombre).group_by(Reservation.statut).order_by(nombre.desc())
    ).all()
    return [{"statut": statut, "nombre": n} for statut, n in lignes]


@router.get("/revenus-restaurant", response_model=list[RevenuParJour])
def revenus_restaurant(
    jours: int = Query(7, ge=1, le=90, description="Nombre de jours à analyser"),
    session: Session = Depends(obtenir_session),
):
    """Évolution du chiffre d'affaires du restaurant sur les N derniers jours."""
    jour = func.date(Commande.date_commande).label("jour")
    lignes = session.execute(
        select(jour, func.coalesce(func.sum(Commande.montant_total), 0))
        .where(Commande.statut != "annulee", func.date(Commande.date_commande) >= date.today() - timedelta(days=jours))
        .group_by(jour)
        .order_by(jour)
    ).all()
    return [{"jour": j.isoformat(), "montant": float(m)} for j, m in lignes]


@router.get("/top-produits", response_model=list[TopProduit])
def top_produits(
    limite: int = Query(5, ge=1, le=20, description="Nombre de produits à retourner"),
    session: Session = Depends(obtenir_session),
):
    """Produits les plus vendus du restaurant (par quantité)."""
    quantite = func.sum(CommandeProduit.quantite).label("quantite_vendue")
    revenu = func.sum(CommandeProduit.quantite * CommandeProduit.prix_unitaire).label("revenu")
    lignes = session.execute(
        select(ProduitMenu.nom, quantite, revenu)
        .join(CommandeProduit, CommandeProduit.id_produit == ProduitMenu.id_produit)
        .join(Commande, Commande.id_commande == CommandeProduit.id_commande)
        .where(Commande.statut != "annulee")
        .group_by(ProduitMenu.nom)
        .order_by(quantite.desc())
        .limit(limite)
    ).all()
    return [{"nom": n, "quantite_vendue": int(q), "revenu": float(r)} for n, q, r in lignes]
