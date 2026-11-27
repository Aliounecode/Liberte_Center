"""
Routes de gestion des produits du menu (restaurant Café L'Envol).

Lecture : publique (consultation du menu).
Création / modification / suppression : vendeur et admin.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.base_de_donnees import obtenir_connexion
from app.securite import exiger_roles
from app.schemas.produit_menu import ProduitCreation, ProduitModification, ProduitReponse

router = APIRouter(prefix="/produits", tags=["Produits (Menu)"])


@router.get("", response_model=list[ProduitReponse])
def lister_produits(
    categorie: Optional[str] = Query(None, description="Filtrer par catégorie"),
    disponible: Optional[bool] = Query(None, description="Filtrer par disponibilité"),
    conn=Depends(obtenir_connexion),
):
    """Liste les produits du menu (accès public)."""
    requete = "SELECT * FROM produits_menu WHERE 1=1"
    parametres = []

    if categorie is not None:
        requete += " AND categorie = %s"
        parametres.append(categorie)
    if disponible is not None:
        requete += " AND disponible = %s"
        parametres.append(disponible)

    requete += " ORDER BY categorie, nom"

    with conn.cursor() as cur:
        cur.execute(requete, parametres)
        return cur.fetchall()


@router.get("/categories", response_model=list[str])
def lister_categories(conn=Depends(obtenir_connexion)):
    """Liste les catégories distinctes présentes dans le menu (utile pour le frontend)."""
    with conn.cursor() as cur:
        cur.execute("SELECT DISTINCT categorie FROM produits_menu ORDER BY categorie")
        return [ligne["categorie"] for ligne in cur.fetchall()]


@router.get("/{id_produit}", response_model=ProduitReponse)
def obtenir_produit(id_produit: int, conn=Depends(obtenir_connexion)):
    """Détail d'un produit (accès public)."""
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM produits_menu WHERE id_produit = %s", (id_produit,))
        produit = cur.fetchone()
    if produit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produit introuvable")
    return produit


@router.post(
    "",
    response_model=ProduitReponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exiger_roles("vendeur", "admin"))],
)
def creer_produit(donnees: ProduitCreation, conn=Depends(obtenir_connexion)):
    """Ajoute un produit au menu (vendeur ou admin)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO produits_menu (nom, description, prix, categorie, disponible, stock_actuel, seuil_alerte)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                donnees.nom, donnees.description, donnees.prix, donnees.categorie,
                donnees.disponible,
                donnees.stock_actuel if donnees.stock_actuel is not None else 0,
                donnees.seuil_alerte if donnees.seuil_alerte is not None else 5,
            ),
        )
        produit = cur.fetchone()
        conn.commit()
    return produit


@router.put(
    "/{id_produit}",
    response_model=ProduitReponse,
    dependencies=[Depends(exiger_roles("vendeur", "admin"))],
)
def modifier_produit(id_produit: int, donnees: ProduitModification, conn=Depends(obtenir_connexion)):
    """Modifie un produit (vendeur ou admin)."""
    champs_fournis = donnees.model_dump(exclude_unset=True)
    if not champs_fournis:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Aucune donnée à modifier")

    with conn.cursor() as cur:
        cur.execute("SELECT id_produit FROM produits_menu WHERE id_produit = %s", (id_produit,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produit introuvable")

        clauses = ", ".join(f"{champ} = %s" for champ in champs_fournis)
        valeurs = list(champs_fournis.values())
        valeurs.append(id_produit)

        cur.execute(f"UPDATE produits_menu SET {clauses} WHERE id_produit = %s RETURNING *", valeurs)
        produit = cur.fetchone()
        conn.commit()
    return produit


@router.delete(
    "/{id_produit}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(exiger_roles("vendeur", "admin"))],
)
def supprimer_produit(id_produit: int, conn=Depends(obtenir_connexion)):
    """
    Supprime un produit du menu.
    Échoue si le produit est référencé dans des commandes (contrainte FK RESTRICT).
    Astuce : préférer le passer en 'disponible = false' plutôt que le supprimer.
    """
    with conn.cursor() as cur:
        cur.execute("SELECT id_produit FROM produits_menu WHERE id_produit = %s", (id_produit,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produit introuvable")
        try:
            cur.execute("DELETE FROM produits_menu WHERE id_produit = %s", (id_produit,))
            conn.commit()
        except Exception:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Impossible de supprimer : ce produit figure dans des commandes. Rendez-le indisponible à la place.",
            )
    return None