"""
Routes de gestion des produits du menu (restaurant Café L'Envol).

Lecture : publique (consultation du menu).
Création / modification / suppression / photo : vendeur et admin.
Les photos sont stockées sur Cloudinary.
"""
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.modeles.produit_menu import ProduitMenu
from app.schemas.produit_menu import ProduitCreation, ProduitModification, ProduitReponse
from app.securite import exiger_roles
from app.televersement import supprimer_image, televerser_image

router = APIRouter(prefix="/produits", tags=["Produits (Menu)"])

ROLES_MENU = Depends(exiger_roles("vendeur", "admin"))


def _produit_ou_404(session: Session, id_produit: int) -> ProduitMenu:
    produit = session.get(ProduitMenu, id_produit)
    if produit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produit introuvable")
    return produit


@router.get("", response_model=list[ProduitReponse])
def lister_produits(
    categorie: Optional[str] = Query(None, description="Filtrer par catégorie"),
    disponible: Optional[bool] = Query(None, description="Filtrer par disponibilité"),
    session: Session = Depends(obtenir_session),
):
    """Liste les produits du menu (accès public)."""
    requete = select(ProduitMenu).order_by(ProduitMenu.categorie, ProduitMenu.nom)
    if categorie is not None:
        requete = requete.where(ProduitMenu.categorie == categorie)
    if disponible is not None:
        requete = requete.where(ProduitMenu.disponible == disponible)
    return session.scalars(requete).all()


@router.get("/categories", response_model=list[str])
def lister_categories(session: Session = Depends(obtenir_session)):
    """Liste les catégories distinctes présentes dans le menu (utile pour le frontend)."""
    return session.scalars(select(ProduitMenu.categorie).distinct().order_by(ProduitMenu.categorie)).all()


@router.get("/{id_produit}", response_model=ProduitReponse)
def obtenir_produit(id_produit: int, session: Session = Depends(obtenir_session)):
    """Détail d'un produit (accès public)."""
    return _produit_ou_404(session, id_produit)


@router.post("", response_model=ProduitReponse, status_code=status.HTTP_201_CREATED, dependencies=[ROLES_MENU])
def creer_produit(donnees: ProduitCreation, session: Session = Depends(obtenir_session)):
    """Ajoute un produit au menu (vendeur ou admin)."""
    produit = ProduitMenu(
        nom=donnees.nom,
        description=donnees.description,
        prix=donnees.prix,
        categorie=donnees.categorie,
        disponible=donnees.disponible,
        photo_url=donnees.photo_url,
        stock_actuel=donnees.stock_actuel if donnees.stock_actuel is not None else 0,
        seuil_alerte=donnees.seuil_alerte if donnees.seuil_alerte is not None else 5,
    )
    session.add(produit)
    session.commit()
    session.refresh(produit)
    return produit


@router.put("/{id_produit}", response_model=ProduitReponse, dependencies=[ROLES_MENU])
def modifier_produit(id_produit: int, donnees: ProduitModification, session: Session = Depends(obtenir_session)):
    """Modifie un produit (vendeur ou admin)."""
    champs_fournis = donnees.model_dump(exclude_unset=True)
    if not champs_fournis:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Aucune donnée à modifier")

    produit = _produit_ou_404(session, id_produit)
    for champ, valeur in champs_fournis.items():
        setattr(produit, champ, valeur)
    session.commit()
    session.refresh(produit)
    return produit


@router.put("/{id_produit}/reapprovisionner", response_model=ProduitReponse, dependencies=[ROLES_MENU])
def reapprovisionner_produit(
    id_produit: int,
    quantite: int = Query(..., gt=0, le=100000, description="Quantité à ajouter au stock"),
    session: Session = Depends(obtenir_session),
):
    """Ajoute une quantité au stock d'un produit (vendeur ou admin). Verrou de ligne : pas de perte en cas d'ajouts simultanés."""
    produit = session.scalar(
        select(ProduitMenu).where(ProduitMenu.id_produit == id_produit).with_for_update()
    )
    if produit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produit introuvable")
    produit.stock_actuel += quantite
    session.commit()
    session.refresh(produit)
    return produit


@router.post("/{id_produit}/photo", response_model=ProduitReponse, dependencies=[ROLES_MENU])
def definir_photo_produit(
    id_produit: int,
    fichier: UploadFile = File(..., description="Image JPEG, PNG ou WebP"),
    session: Session = Depends(obtenir_session),
):
    """Téléverse (ou remplace) la photo d'un produit sur Cloudinary."""
    produit = _produit_ou_404(session, id_produit)
    ancienne = produit.photo_public_id

    image = televerser_image(fichier, "produits")
    produit.photo_url = image.url
    produit.photo_public_id = image.public_id
    session.commit()
    session.refresh(produit)

    supprimer_image(ancienne)
    return produit


@router.delete("/{id_produit}/photo", response_model=ProduitReponse, dependencies=[ROLES_MENU])
def retirer_photo_produit(id_produit: int, session: Session = Depends(obtenir_session)):
    """Retire la photo d'un produit (et la supprime de Cloudinary)."""
    produit = _produit_ou_404(session, id_produit)
    ancienne = produit.photo_public_id
    produit.photo_url = None
    produit.photo_public_id = None
    session.commit()
    session.refresh(produit)
    supprimer_image(ancienne)
    return produit


@router.delete("/{id_produit}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[ROLES_MENU])
def supprimer_produit(id_produit: int, session: Session = Depends(obtenir_session)):
    """
    Supprime un produit du menu.
    Échoue si le produit est référencé dans des commandes (contrainte FK RESTRICT).
    Astuce : préférer le passer en 'disponible = false' plutôt que le supprimer.
    """
    produit = _produit_ou_404(session, id_produit)
    ancienne = produit.photo_public_id
    try:
        session.delete(produit)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Impossible de supprimer : ce produit figure dans des commandes. Rendez-le indisponible à la place.",
        )
    supprimer_image(ancienne)
    return None
