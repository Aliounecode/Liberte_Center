"""
Routes de gestion des commandes (restaurant Café L'Envol).

Logique métier :
- Le vendeur enregistre une commande au point de vente.
- Le montant total est calculé à la création à partir des lignes (prix figés).
- Les produits indisponibles ne peuvent pas être commandés.
- Le stock est verrouillé, vérifié puis décrémenté à chaque vente (blocage si insuffisant).
- Le prix unitaire est figé au moment de la commande (historique des prix).
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.base_de_donnees import obtenir_session
from app.modeles.commande import Commande, CommandeProduit
from app.modeles.produit_menu import ProduitMenu
from app.modeles.utilisateur import Utilisateur
from app.schemas.commande import CommandeCreation, CommandeReponse, CommandeStatut
from app.securite import exiger_roles, utilisateur_courant

router = APIRouter(prefix="/commandes", tags=["Commandes (Restaurant)"])


def _requete_commande():
    return select(Commande).options(
        selectinload(Commande.lignes).selectinload(CommandeProduit.produit),
        selectinload(Commande.vendeur),
    )


def _vers_reponse(c: Commande) -> dict:
    """Transforme une commande ORM en dictionnaire conforme à CommandeReponse."""
    lignes = sorted(c.lignes, key=lambda l: l.produit.nom)
    return {
        "id_commande": c.id_commande,
        "id_client": c.id_client,
        "id_vendeur": c.id_vendeur,
        "date_commande": c.date_commande,
        "montant_total": float(c.montant_total),
        "statut": c.statut,
        "mode_paiement": c.mode_paiement,
        "notes": c.notes,
        "client_nom": c.client_nom,
        "vendeur_nom": c.vendeur.nom_complet if c.vendeur else None,
        "lignes": [
            {
                "id_produit": l.id_produit,
                "nom_produit": l.produit.nom,
                "quantite": l.quantite,
                "prix_unitaire": float(l.prix_unitaire),
                "sous_total": float(l.quantite * l.prix_unitaire),
            }
            for l in lignes
        ],
    }


def _commande_ou_404(session: Session, id_commande: int) -> Commande:
    commande = session.scalar(_requete_commande().where(Commande.id_commande == id_commande))
    if commande is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commande introuvable")
    return commande


@router.post(
    "",
    response_model=CommandeReponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exiger_roles("vendeur", "admin"))],
)
def creer_commande(
    donnees: CommandeCreation,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """Le vendeur enregistre une nouvelle commande. Le stock est vérifié puis décrémenté."""
    # Regrouper les quantités si un même produit est listé plusieurs fois
    quantites: dict[int, int] = {}
    for ligne in donnees.lignes:
        quantites[ligne.id_produit] = quantites.get(ligne.id_produit, 0) + ligne.quantite

    # Verrou de ligne : deux ventes simultanées ne peuvent pas consommer le même stock
    produits = {
        p.id_produit: p
        for p in session.scalars(
            select(ProduitMenu)
            .where(ProduitMenu.id_produit.in_(quantites.keys()))
            .order_by(ProduitMenu.id_produit)
            .with_for_update()
        ).all()
    }

    manquants = [pid for pid in quantites if pid not in produits]
    if manquants:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Produit(s) introuvable(s) : {manquants}")

    indisponibles = [produits[pid].nom for pid in quantites if not produits[pid].disponible]
    if indisponibles:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=f"Produit(s) indisponible(s) : {', '.join(indisponibles)}"
        )

    stock_insuffisant = [
        f"{produits[pid].nom} (reste {produits[pid].stock_actuel}, demandé {qte})"
        for pid, qte in quantites.items()
        if produits[pid].stock_actuel < qte
    ]
    if stock_insuffisant:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=f"Stock insuffisant : {', '.join(stock_insuffisant)}"
        )

    if donnees.id_client is not None and session.get(Utilisateur, donnees.id_client) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")

    commande = Commande(
        id_client=donnees.id_client,
        client_nom=donnees.client_nom,
        id_vendeur=utilisateur.id_utilisateur,
        statut="en_preparation",
        mode_paiement=donnees.mode_paiement,
        notes=donnees.notes,
        montant_total=sum(float(produits[pid].prix) * qte for pid, qte in quantites.items()),
    )
    for pid, qte in quantites.items():
        commande.lignes.append(CommandeProduit(id_produit=pid, quantite=qte, prix_unitaire=produits[pid].prix))
        produits[pid].stock_actuel -= qte

    session.add(commande)
    session.commit()
    return _vers_reponse(_commande_ou_404(session, commande.id_commande))


@router.get("", response_model=list[CommandeReponse], dependencies=[Depends(exiger_roles("vendeur", "admin", "gestionnaire"))])
def lister_commandes(
    statut: Optional[str] = Query(None, description="Filtrer par statut"),
    session: Session = Depends(obtenir_session),
):
    """Liste les commandes (vendeur, gestionnaire, admin)."""
    requete = _requete_commande().order_by(Commande.date_commande.desc())
    if statut is not None:
        requete = requete.where(Commande.statut == statut)
    return [_vers_reponse(c) for c in session.scalars(requete).all()]


@router.get(
    "/{id_commande}",
    response_model=CommandeReponse,
    dependencies=[Depends(exiger_roles("vendeur", "admin", "gestionnaire"))],
)
def obtenir_commande(id_commande: int, session: Session = Depends(obtenir_session)):
    """Détail d'une commande."""
    return _vers_reponse(_commande_ou_404(session, id_commande))


@router.put(
    "/{id_commande}/statut",
    response_model=CommandeReponse,
    dependencies=[Depends(exiger_roles("vendeur", "admin"))],
)
def changer_statut(id_commande: int, donnees: CommandeStatut, session: Session = Depends(obtenir_session)):
    """Change le statut d'une commande (en_preparation → prete → servie, ou annulee)."""
    commande = _commande_ou_404(session, id_commande)

    if commande.statut in ("servie", "annulee"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Une commande {commande.statut} ne peut plus changer de statut",
        )

    commande.statut = donnees.statut
    session.commit()
    return _vers_reponse(_commande_ou_404(session, id_commande))
