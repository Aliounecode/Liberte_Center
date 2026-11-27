"""
Routes de gestion des espaces de coworking.
Lecture : publique (les clients consultent le catalogue).
Création / modification / suppression : réservées au gestionnaire et à l'admin.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.base_de_donnees import obtenir_connexion
from app.securite import exiger_roles
from app.schemas.espace import EspaceCreation, EspaceModification, EspaceReponse

router = APIRouter(prefix="/espaces", tags=["Espaces"])


@router.get("", response_model=list[EspaceReponse])
def lister_espaces(
    disponible: Optional[bool] = Query(None, description="Filtrer par disponibilité"),
    type: Optional[str] = Query(None, description="Filtrer par type d'espace"),
    conn=Depends(obtenir_connexion),
):
    """
    Liste les espaces (accès public).
    Filtres optionnels : disponibilité et type.
    """
    requete = "SELECT * FROM espaces WHERE 1=1"
    parametres = []

    if disponible is not None:
        requete += " AND disponible = %s"
        parametres.append(disponible)
    if type is not None:
        requete += " AND type = %s"
        parametres.append(type)

    requete += " ORDER BY nom"

    with conn.cursor() as cur:
        cur.execute(requete, parametres)
        return cur.fetchall()


@router.get("/{id_espace}", response_model=EspaceReponse)
def obtenir_espace(id_espace: int, conn=Depends(obtenir_connexion)):
    """Détail d'un espace (accès public)."""
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM espaces WHERE id_espace = %s", (id_espace,))
        espace = cur.fetchone()
    if espace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Espace introuvable")
    return espace


@router.post(
    "",
    response_model=EspaceReponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def creer_espace(donnees: EspaceCreation, conn=Depends(obtenir_connexion)):
    """Crée un nouvel espace (gestionnaire ou admin)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO espaces (nom, type, capacite, prix_jour, prix_demi_journee, prix_mois,
                                 description, equipements, disponible, photo_url)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                donnees.nom, donnees.type, donnees.capacite, donnees.prix_jour,
                donnees.prix_demi_journee, donnees.prix_mois, donnees.description,
                donnees.equipements, donnees.disponible, donnees.photo_url,
            ),
        )
        nouvel_espace = cur.fetchone()
        conn.commit()
    return nouvel_espace


@router.put(
    "/{id_espace}",
    response_model=EspaceReponse,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def modifier_espace(id_espace: int, donnees: EspaceModification, conn=Depends(obtenir_connexion)):
    """Modifie un espace existant (gestionnaire ou admin)."""
    # Ne garder que les champs réellement fournis
    champs_fournis = donnees.model_dump(exclude_unset=True)
    if not champs_fournis:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Aucune donnée à modifier",
        )

    with conn.cursor() as cur:
        # Vérifier l'existence
        cur.execute("SELECT id_espace FROM espaces WHERE id_espace = %s", (id_espace,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Espace introuvable")

        # Construire dynamiquement la clause SET
        clauses = ", ".join(f"{champ} = %s" for champ in champs_fournis)
        valeurs = list(champs_fournis.values())
        valeurs.append(id_espace)

        cur.execute(f"UPDATE espaces SET {clauses} WHERE id_espace = %s RETURNING *", valeurs)
        espace_modifie = cur.fetchone()
        conn.commit()
    return espace_modifie


@router.delete(
    "/{id_espace}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def supprimer_espace(id_espace: int, conn=Depends(obtenir_connexion)):
    """
    Supprime un espace, UNIQUEMENT s'il n'a aucune réservation associée.
    Sinon on refuse (protection de l'intégrité) : mieux vaut le désactiver.
    """
    with conn.cursor() as cur:
        # Vérifier que l'espace existe
        cur.execute("SELECT nom FROM espaces WHERE id_espace = %s", (id_espace,))
        espace = cur.fetchone()
        if espace is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Espace introuvable")

        # Vérifier s'il a des réservations
        cur.execute(
            "SELECT COUNT(*) AS nb FROM reservations_espaces WHERE id_espace = %s",
            (id_espace,),
        )
        nb_reservations = cur.fetchone()["nb"]

        if nb_reservations > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Impossible de supprimer « {espace['nom']} » : "
                    f"{nb_reservations} réservation(s) y sont liées. Désactivez-le plutôt."
                ),
            )

        # Aucune réservation -> suppression autorisée
        cur.execute("DELETE FROM espaces WHERE id_espace = %s", (id_espace,))
        conn.commit()

    return None