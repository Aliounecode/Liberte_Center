"""
Routes de statistiques d'aide à la décision (gestionnaire et admin) :
stocks, tarification, personnel.
"""
from datetime import date as date_type

from fastapi import APIRouter, Depends
from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session, selectinload

from app.base_de_donnees import obtenir_session
from app.modeles.commande import Commande, CommandeProduit
from app.modeles.espace import Espace
from app.modeles.paiement import Paiement
from app.modeles.produit_menu import ProduitMenu
from app.modeles.reservation import Reservation, reservations_espaces
from app.securite import exiger_roles

router = APIRouter(
    prefix="/statistiques",
    tags=["Statistiques"],
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)


@router.get("/produits")
def stats_produits(session: Session = Depends(obtenir_session)):
    """Aide à la décision STOCKS : quels produits se vendent le plus / le moins."""
    quantite = func.coalesce(func.sum(CommandeProduit.quantite), 0).label("quantite_vendue")
    chiffre = func.coalesce(func.sum(CommandeProduit.quantite * CommandeProduit.prix_unitaire), 0).label("ca")

    lignes = session.execute(
        select(ProduitMenu.nom, ProduitMenu.categorie, quantite, chiffre)
        .outerjoin(CommandeProduit, CommandeProduit.id_produit == ProduitMenu.id_produit)
        .outerjoin(
            Commande,
            (Commande.id_commande == CommandeProduit.id_commande) & (Commande.statut != "annulee"),
        )
        .group_by(ProduitMenu.id_produit, ProduitMenu.nom, ProduitMenu.categorie)
        .order_by(quantite.desc())
    ).all()
    # NB : la jointure externe sur Commande est conservée pour parité avec l'ancienne requête SQL.

    return {
        "produits": [
            {"nom": n, "categorie": c, "quantite_vendue": int(q), "chiffre_affaires": float(ca)}
            for n, c, q, ca in lignes
        ]
    }


@router.get("/espaces")
def stats_espaces(session: Session = Depends(obtenir_session)):
    """Aide à la décision TARIFICATION : quels espaces et quels types de location marchent le mieux."""
    nb = func.count(Reservation.id_reservation).label("nb_reservations")
    revenus = func.coalesce(func.sum(Reservation.montant_total), 0).label("revenus")

    espaces = session.execute(
        select(Espace.nom, nb, revenus)
        .outerjoin(reservations_espaces, reservations_espaces.c.id_espace == Espace.id_espace)
        .outerjoin(
            Reservation,
            (Reservation.id_reservation == reservations_espaces.c.id_reservation) & (Reservation.statut != "annulee"),
        )
        .group_by(Espace.id_espace, Espace.nom)
        .order_by(nb.desc())
    ).all()

    types = session.execute(
        select(Reservation.type_location, func.count())
        .where(Reservation.statut != "annulee")
        .group_by(Reservation.type_location)
    ).all()

    return {
        "espaces": [{"nom": n, "nb_reservations": int(c), "revenus": float(r)} for n, c, r in espaces],
        "types_location": [{"type": t, "nombre": int(c)} for t, c in types],
    }


@router.get("/activite")
def stats_activite(session: Session = Depends(obtenir_session)):
    """Aide à la décision PERSONNEL : à quels moments l'activité est la plus forte."""
    jour_resa = extract("dow", Reservation.date_creation).label("jour")
    resa = session.execute(
        select(jour_resa, func.count()).where(Reservation.statut != "annulee").group_by(jour_resa).order_by(jour_resa)
    ).all()

    jour_cmd = extract("dow", Commande.date_commande).label("jour")
    cmd = session.execute(
        select(jour_cmd, func.count()).where(Commande.statut != "annulee").group_by(jour_cmd).order_by(jour_cmd)
    ).all()

    return {
        "reservations_par_jour": [{"jour": int(j), "nombre": int(n)} for j, n in resa],
        "commandes_par_jour": [{"jour": int(j), "nombre": int(n)} for j, n in cmd],
    }


@router.get("/activite-jour")
def activite_jour(jour: date_type, session: Session = Depends(obtenir_session)):
    """Rapport d'activité pour une date donnée : réservations créées et paiements encaissés ce jour."""
    reservations = session.scalars(
        select(Reservation)
        .options(selectinload(Reservation.client))
        .where(func.date(Reservation.date_creation) == jour)
        .order_by(Reservation.date_creation.desc())
    ).all()

    paiements = session.scalars(
        select(Paiement)
        .where(func.date(Paiement.date_paiement) == jour, Paiement.statut == "confirme")
        .order_by(Paiement.date_paiement.desc())
    ).all()

    return {
        "date": jour.isoformat(),
        "synthese": {
            "nb_reservations": len(reservations),
            "nb_paiements": len(paiements),
            "total_encaisse": sum(float(p.montant) for p in paiements),
        },
        "reservations": [
            {
                "id_reservation": r.id_reservation,
                "statut": r.statut,
                "montant_total": float(r.montant_total),
                "type_location": r.type_location,
                "creneau": r.creneau,
                "heure_debut": r.heure_debut.isoformat(),
                "heure_fin": r.heure_fin.isoformat(),
                "montant_ht": float(r.montant_ht),
                "montant_tva": float(r.montant_tva),
                "client": r.client_nom or (r.client.nom_complet if r.client else None) or f"Client #{r.id_reservation}",
                "heure": r.date_creation.strftime("%H:%M") if r.date_creation else "",
            }
            for r in reservations
        ],
        "paiements": [
            {
                "id_paiement": p.id_paiement,
                "montant": float(p.montant),
                "mode_paiement": p.mode_paiement,
                "type_paiement": p.type_paiement,
                "id_reservation": p.id_reservation,
                "heure": p.date_paiement.strftime("%H:%M") if p.date_paiement else "",
            }
            for p in paiements
        ],
    }
