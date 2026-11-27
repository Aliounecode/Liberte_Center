"""
Routes de gestion des commandes (restaurant Café L'Envol).

Logique métier :
- Le vendeur enregistre une commande au point de vente.
- Le montant total est recalculé automatiquement par un trigger PostgreSQL
  à chaque insertion/modification/suppression de ligne (commande_produits).
- Les produits indisponibles ne peuvent pas être commandés.
- Le stock est vérifié puis décrémenté à chaque vente (blocage si insuffisant).
- Le prix unitaire est figé au moment de la commande (historique des prix).
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.base_de_donnees import obtenir_connexion
from app.securite import utilisateur_courant, exiger_roles
from app.schemas.commande import (
    CommandeCreation,
    CommandeStatut,
    CommandeReponse,
)

router = APIRouter(prefix="/commandes", tags=["Commandes (Restaurant)"])


def _charger_commande(conn, id_commande: int) -> Optional[dict]:
    """Charge une commande avec ses lignes détaillées."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT c.*,
                   (v.prenom || ' ' || v.nom) AS vendeur_nom
            FROM commandes c
            LEFT JOIN utilisateurs v ON v.id_utilisateur = c.id_vendeur
            WHERE c.id_commande = %s
            """,
            (id_commande,),
        )
        commande = cur.fetchone()
        if commande is None:
            return None

        cur.execute(
            """
            SELECT cp.id_produit, p.nom AS nom_produit, cp.quantite, cp.prix_unitaire,
                   (cp.quantite * cp.prix_unitaire) AS sous_total
            FROM commande_produits cp
            JOIN produits_menu p ON p.id_produit = cp.id_produit
            WHERE cp.id_commande = %s
            ORDER BY p.nom
            """,
            (id_commande,),
        )
        lignes = cur.fetchall()

    commande["montant_total"] = float(commande["montant_total"])
    commande["lignes"] = [
        {**l, "prix_unitaire": float(l["prix_unitaire"]), "sous_total": float(l["sous_total"])}
        for l in lignes
    ]
    return commande


@router.post(
    "",
    response_model=CommandeReponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exiger_roles("vendeur", "admin"))],
)
def creer_commande(
    donnees: CommandeCreation,
    utilisateur: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """
    Le vendeur enregistre une nouvelle commande.
    Le stock est vérifié puis décrémenté. Le montant total est calculé par le trigger.
    """
    # Regrouper les quantités si un même produit est listé plusieurs fois
    quantites: dict[int, int] = {}
    for ligne in donnees.lignes:
        quantites[ligne.id_produit] = quantites.get(ligne.id_produit, 0) + ligne.quantite

    ids_produits = list(quantites.keys())

    # Vérifier l'existence, la disponibilité ET le stock des produits
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id_produit, nom, prix, disponible, stock_actuel FROM produits_menu WHERE id_produit = ANY(%s)",
            (ids_produits,),
        )
        produits = {p["id_produit"]: p for p in cur.fetchall()}

    manquants = [pid for pid in ids_produits if pid not in produits]
    if manquants:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Produit(s) introuvable(s) : {manquants}",
        )

    indisponibles = [produits[pid]["nom"] for pid in ids_produits if not produits[pid]["disponible"]]
    if indisponibles:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Produit(s) indisponible(s) : {', '.join(indisponibles)}",
        )

    # Vérifier que le stock est suffisant pour chaque produit
    stock_insuffisant = [
        f"{produits[pid]['nom']} (reste {produits[pid]['stock_actuel']}, demandé {qte})"
        for pid, qte in quantites.items()
        if produits[pid]["stock_actuel"] < qte
    ]
    if stock_insuffisant:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Stock insuffisant : {', '.join(stock_insuffisant)}",
        )

    # Vérifier le client si fourni
    if donnees.id_client is not None:
        with conn.cursor() as cur:
            cur.execute("SELECT id_utilisateur FROM utilisateurs WHERE id_utilisateur = %s", (donnees.id_client,))
            if cur.fetchone() is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")

    # Créer la commande, les lignes, et décrémenter le stock (le trigger calcule le total)
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO commandes (id_client, client_nom, id_vendeur, statut, mode_paiement, notes)
            VALUES (%s, %s, %s, 'en_preparation', %s, %s)
            RETURNING id_commande
            """,
            (donnees.id_client, donnees.client_nom, utilisateur["id_utilisateur"], donnees.mode_paiement, donnees.notes),
        )
        id_commande = cur.fetchone()["id_commande"]

        for pid, qte in quantites.items():
            cur.execute(
                """
                INSERT INTO commande_produits (id_commande, id_produit, quantite, prix_unitaire)
                VALUES (%s, %s, %s, %s)
                """,
                (id_commande, pid, qte, produits[pid]["prix"]),
            )
            # Décrémenter le stock du produit vendu
            cur.execute(
                "UPDATE produits_menu SET stock_actuel = stock_actuel - %s WHERE id_produit = %s",
                (qte, pid),
            )
        conn.commit()

    return _charger_commande(conn, id_commande)


@router.get("", response_model=list[CommandeReponse])
def lister_commandes(
    statut: Optional[str] = Query(None, description="Filtrer par statut"),
    utilisateur: dict = Depends(exiger_roles("vendeur", "admin", "gestionnaire")),
    conn=Depends(obtenir_connexion),
):
    """Liste les commandes (vendeur, gestionnaire, admin)."""
    requete = "SELECT id_commande FROM commandes WHERE 1=1"
    parametres = []
    if statut is not None:
        requete += " AND statut = %s"
        parametres.append(statut)
    requete += " ORDER BY date_commande DESC"

    with conn.cursor() as cur:
        cur.execute(requete, parametres)
        ids = [ligne["id_commande"] for ligne in cur.fetchall()]

    return [_charger_commande(conn, id_c) for id_c in ids]


@router.get(
    "/{id_commande}",
    response_model=CommandeReponse,
    dependencies=[Depends(exiger_roles("vendeur", "admin", "gestionnaire"))],
)
def obtenir_commande(id_commande: int, conn=Depends(obtenir_connexion)):
    """Détail d'une commande."""
    commande = _charger_commande(conn, id_commande)
    if commande is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commande introuvable")
    return commande


@router.put(
    "/{id_commande}/statut",
    response_model=CommandeReponse,
    dependencies=[Depends(exiger_roles("vendeur", "admin"))],
)
def changer_statut(id_commande: int, donnees: CommandeStatut, conn=Depends(obtenir_connexion)):
    """Change le statut d'une commande (en_preparation → prete → servie, ou annulee)."""
    with conn.cursor() as cur:
        cur.execute("SELECT statut FROM commandes WHERE id_commande = %s", (id_commande,))
        commande = cur.fetchone()
        if commande is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commande introuvable")

        if commande["statut"] in ("servie", "annulee"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Une commande {commande['statut']} ne peut plus changer de statut",
            )

        cur.execute(
            "UPDATE commandes SET statut = %s WHERE id_commande = %s",
            (donnees.statut, id_commande),
        )
        conn.commit()

    return _charger_commande(conn, id_commande)