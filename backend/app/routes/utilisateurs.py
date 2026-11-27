"""
Routes de gestion des utilisateurs (réservées à l'admin).

L'admin peut :
- Lister tous les utilisateurs (avec filtre par rôle).
- Créer un utilisateur avec n'importe quel rôle (gestionnaire, vendeur, admin...).
- Modifier un utilisateur.
- Activer / désactiver un compte (désactivation = soft delete).

Chaque action sensible est journalisée dans logs_admin.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.base_de_donnees import obtenir_connexion
from app.securite import utilisateur_courant, exiger_roles, hacher_mot_de_passe
from app.journalisation import enregistrer_log
from app.schemas.utilisateur import (
    CreationUtilisateur,
    UtilisateurModification,
    UtilisateurReponse,
)

router = APIRouter(prefix="/utilisateurs", tags=["Utilisateurs (Admin)"])


@router.get(
    "",
    response_model=list[UtilisateurReponse],
    dependencies=[Depends(exiger_roles("admin"))],
)
def lister_utilisateurs(
    role: Optional[str] = Query(None, description="Filtrer par rôle"),
    actif: Optional[bool] = Query(None, description="Filtrer par statut actif/inactif"),
    conn=Depends(obtenir_connexion),
):
    """Liste tous les utilisateurs (admin uniquement)."""
    requete = "SELECT * FROM utilisateurs WHERE 1=1"
    parametres = []
    if role is not None:
        requete += " AND role = %s"
        parametres.append(role)
    if actif is not None:
        requete += " AND actif = %s"
        parametres.append(actif)
    requete += " ORDER BY date_inscription DESC"

    with conn.cursor() as cur:
        cur.execute(requete, parametres)
        return cur.fetchall()


@router.get(
    "/{id_utilisateur}",
    dependencies=[Depends(exiger_roles("admin"))],
)
def obtenir_utilisateur(id_utilisateur: int, conn=Depends(obtenir_connexion)):
    """Détail complet d'un utilisateur (admin uniquement), avec ses statistiques d'activité."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id_utilisateur, nom, prenom, email, telephone, role, actif,
                   date_inscription, points_fidelite
            FROM utilisateurs WHERE id_utilisateur = %s
            """,
            (id_utilisateur,),
        )
        u = cur.fetchone()
        if u is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")

        # Compter son activité (pour information)
        cur.execute("SELECT COUNT(*) AS nb FROM reservations WHERE id_client = %s", (id_utilisateur,))
        nb_resa = cur.fetchone()["nb"]

        cur.execute("SELECT COUNT(*) AS nb FROM commandes WHERE id_vendeur = %s", (id_utilisateur,))
        nb_cmd_vendeur = cur.fetchone()["nb"]

        cur.execute("SELECT COUNT(*) AS nb FROM reservations WHERE id_gestionnaire = %s", (id_utilisateur,))
        nb_resa_gerees = cur.fetchone()["nb"]

    return {
        **u,
        "date_inscription": u["date_inscription"].isoformat() if u["date_inscription"] else None,
        "nb_reservations": nb_resa,
        "nb_commandes_vendeur": nb_cmd_vendeur,
        "nb_reservations_gerees": nb_resa_gerees,
    }

@router.post(
    "",
    response_model=UtilisateurReponse,
    status_code=status.HTTP_201_CREATED,
)
def creer_utilisateur(
    donnees: CreationUtilisateur,
    admin: dict = Depends(exiger_roles("admin")),
    conn=Depends(obtenir_connexion),
):
    """Crée un utilisateur avec un rôle choisi (admin uniquement)."""
    with conn.cursor() as cur:
        cur.execute("SELECT id_utilisateur FROM utilisateurs WHERE email = %s", (donnees.email,))
        if cur.fetchone() is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet email est déjà utilisé")

        mot_de_passe_hache = hacher_mot_de_passe(donnees.mot_de_passe)
        cur.execute(
            """
            INSERT INTO utilisateurs (nom, prenom, email, mot_de_passe, telephone, role)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                donnees.nom, donnees.prenom, donnees.email, mot_de_passe_hache,
                donnees.telephone, donnees.role,
            ),
        )
        nouvel_utilisateur = cur.fetchone()

        enregistrer_log(
            conn, admin["id_utilisateur"], "creation_utilisateur",
            "utilisateur", nouvel_utilisateur["id_utilisateur"],
            f"Création d'un compte {donnees.role} : {donnees.email}",
        )
        conn.commit()

    return nouvel_utilisateur


@router.put(
    "/{id_utilisateur}",
    response_model=UtilisateurReponse,
)
def modifier_utilisateur(
    id_utilisateur: int,
    donnees: UtilisateurModification,
    admin: dict = Depends(exiger_roles("admin")),
    conn=Depends(obtenir_connexion),
):
    """Modifie un utilisateur (admin uniquement)."""
    champs_fournis = donnees.model_dump(exclude_unset=True)
    if not champs_fournis:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Aucune donnée à modifier")

    with conn.cursor() as cur:
        cur.execute("SELECT id_utilisateur FROM utilisateurs WHERE id_utilisateur = %s", (id_utilisateur,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")

        # Vérifier l'unicité de l'email si modifié
        if "email" in champs_fournis:
            cur.execute(
                "SELECT id_utilisateur FROM utilisateurs WHERE email = %s AND id_utilisateur <> %s",
                (champs_fournis["email"], id_utilisateur),
            )
            if cur.fetchone() is not None:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet email est déjà utilisé")

        clauses = ", ".join(f"{champ} = %s" for champ in champs_fournis)
        valeurs = list(champs_fournis.values())
        valeurs.append(id_utilisateur)

        cur.execute(f"UPDATE utilisateurs SET {clauses} WHERE id_utilisateur = %s RETURNING *", valeurs)
        utilisateur_modifie = cur.fetchone()

        enregistrer_log(
            conn, admin["id_utilisateur"], "modification_utilisateur",
            "utilisateur", id_utilisateur,
            f"Champs modifiés : {', '.join(champs_fournis.keys())}",
        )
        conn.commit()

    return utilisateur_modifie


@router.put(
    "/{id_utilisateur}/statut",
    response_model=UtilisateurReponse,
)
def activer_desactiver(
    id_utilisateur: int,
    actif: bool = Query(..., description="true = activer, false = désactiver"),
    admin: dict = Depends(exiger_roles("admin")),
    conn=Depends(obtenir_connexion),
):
    """Active ou désactive un compte (admin uniquement). La désactivation empêche la connexion."""
    if id_utilisateur == admin["id_utilisateur"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vous ne pouvez pas désactiver votre propre compte",
        )

    with conn.cursor() as cur:
        cur.execute("SELECT id_utilisateur FROM utilisateurs WHERE id_utilisateur = %s", (id_utilisateur,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")

        cur.execute(
            "UPDATE utilisateurs SET actif = %s WHERE id_utilisateur = %s RETURNING *",
            (actif, id_utilisateur),
        )
        utilisateur = cur.fetchone()

        enregistrer_log(
            conn, admin["id_utilisateur"],
            "activation_compte" if actif else "desactivation_compte",
            "utilisateur", id_utilisateur,
            f"Compte {'activé' if actif else 'désactivé'}",
        )
        conn.commit()

    return utilisateur
@router.delete(
    "/{id_utilisateur}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(exiger_roles("admin"))],
)
def supprimer_utilisateur(
    id_utilisateur: int,
    admin: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """
    Supprime un utilisateur UNIQUEMENT s'il n'a aucun historique lié.
    Sinon, refuse (il faut le désactiver pour préserver l'intégrité).
    """
    # Empêcher un admin de se supprimer lui-même
    if id_utilisateur == admin["id_utilisateur"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Vous ne pouvez pas supprimer votre propre compte.",
        )

    with conn.cursor() as cur:
        cur.execute("SELECT nom, prenom FROM utilisateurs WHERE id_utilisateur = %s", (id_utilisateur,))
        u = cur.fetchone()
        if u is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")

        # Vérifier tout l'historique possible
        cur.execute(
            """
            SELECT
              (SELECT COUNT(*) FROM reservations WHERE id_client = %s) AS resa_client,
              (SELECT COUNT(*) FROM reservations WHERE id_gestionnaire = %s) AS resa_gest,
              (SELECT COUNT(*) FROM commandes WHERE id_vendeur = %s) AS cmd_vendeur,
              (SELECT COUNT(*) FROM commandes WHERE id_client = %s) AS cmd_client,
              (SELECT COUNT(*) FROM points_historique WHERE id_client = %s) AS points
            """,
            (id_utilisateur, id_utilisateur, id_utilisateur, id_utilisateur, id_utilisateur),
        )
        h = cur.fetchone()
        total = h["resa_client"] + h["resa_gest"] + h["cmd_vendeur"] + h["cmd_client"] + h["points"]

        if total > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Impossible de supprimer {u['prenom']} {u['nom']} : "
                    f"ce compte a un historique ({total} élément(s) liés). Désactivez-le plutôt."
                ),
            )

        # Aucun historique -> suppression autorisée
        cur.execute("DELETE FROM utilisateurs WHERE id_utilisateur = %s", (id_utilisateur,))
        conn.commit()

    return None