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

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.journalisation import enregistrer_log
from app.modeles.commande import Commande
from app.modeles.point_historique import PointHistorique
from app.modeles.reservation import Reservation
from app.modeles.utilisateur import Utilisateur
from app.schemas.utilisateur import CreationUtilisateur, UtilisateurModification, UtilisateurReponse
from app.securite import exiger_roles, hacher_mot_de_passe

router = APIRouter(prefix="/utilisateurs", tags=["Utilisateurs (Admin)"])

ADMIN = Depends(exiger_roles("admin"))


def _utilisateur_ou_404(session: Session, id_utilisateur: int) -> Utilisateur:
    utilisateur = session.get(Utilisateur, id_utilisateur)
    if utilisateur is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    return utilisateur


def _email_deja_pris(session: Session, email: str, sauf_id: Optional[int] = None) -> bool:
    requete = select(Utilisateur.id_utilisateur).where(Utilisateur.email == email)
    if sauf_id is not None:
        requete = requete.where(Utilisateur.id_utilisateur != sauf_id)
    return session.scalar(requete) is not None


def _compter(session: Session, modele, colonne, valeur) -> int:
    return session.scalar(select(func.count()).select_from(modele).where(colonne == valeur)) or 0


@router.get("", response_model=list[UtilisateurReponse], dependencies=[ADMIN])
def lister_utilisateurs(
    role: Optional[str] = Query(None, description="Filtrer par rôle"),
    actif: Optional[bool] = Query(None, description="Filtrer par statut actif/inactif"),
    session: Session = Depends(obtenir_session),
):
    """Liste tous les utilisateurs (admin uniquement)."""
    requete = select(Utilisateur).order_by(Utilisateur.date_inscription.desc())
    if role is not None:
        requete = requete.where(Utilisateur.role == role)
    if actif is not None:
        requete = requete.where(Utilisateur.actif == actif)
    return session.scalars(requete).all()


@router.get("/{id_utilisateur}", dependencies=[ADMIN])
def obtenir_utilisateur(id_utilisateur: int, session: Session = Depends(obtenir_session)):
    """Détail complet d'un utilisateur (admin uniquement), avec ses statistiques d'activité."""
    u = _utilisateur_ou_404(session, id_utilisateur)
    return {
        "id_utilisateur": u.id_utilisateur,
        "nom": u.nom,
        "prenom": u.prenom,
        "email": u.email,
        "telephone": u.telephone,
        "role": u.role,
        "actif": u.actif,
        "points_fidelite": u.points_fidelite,
        "date_inscription": u.date_inscription.isoformat() if u.date_inscription else None,
        "nb_reservations": _compter(session, Reservation, Reservation.id_client, id_utilisateur),
        "nb_commandes_vendeur": _compter(session, Commande, Commande.id_vendeur, id_utilisateur),
        "nb_reservations_gerees": _compter(session, Reservation, Reservation.id_gestionnaire, id_utilisateur),
    }


@router.post("", response_model=UtilisateurReponse, status_code=status.HTTP_201_CREATED)
def creer_utilisateur(
    donnees: CreationUtilisateur,
    admin: Utilisateur = Depends(exiger_roles("admin")),
    session: Session = Depends(obtenir_session),
):
    """Crée un utilisateur avec un rôle choisi (admin uniquement)."""
    if _email_deja_pris(session, donnees.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet email est déjà utilisé")

    nouvel_utilisateur = Utilisateur(
        nom=donnees.nom,
        prenom=donnees.prenom,
        email=donnees.email,
        mot_de_passe=hacher_mot_de_passe(donnees.mot_de_passe),
        telephone=donnees.telephone,
        role=donnees.role,
    )
    session.add(nouvel_utilisateur)
    session.flush()  # obtient l'id avant d'écrire le log

    enregistrer_log(
        session, admin.id_utilisateur, "creation_utilisateur", "utilisateur",
        nouvel_utilisateur.id_utilisateur, f"Création d'un compte {donnees.role} : {donnees.email}",
    )
    session.commit()
    session.refresh(nouvel_utilisateur)
    return nouvel_utilisateur


@router.put("/{id_utilisateur}", response_model=UtilisateurReponse)
def modifier_utilisateur(
    id_utilisateur: int,
    donnees: UtilisateurModification,
    admin: Utilisateur = Depends(exiger_roles("admin")),
    session: Session = Depends(obtenir_session),
):
    """Modifie un utilisateur (admin uniquement)."""
    champs_fournis = donnees.model_dump(exclude_unset=True)
    if not champs_fournis:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Aucune donnée à modifier")

    utilisateur = _utilisateur_ou_404(session, id_utilisateur)

    if "email" in champs_fournis and _email_deja_pris(session, champs_fournis["email"], sauf_id=id_utilisateur):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet email est déjà utilisé")

    for champ, valeur in champs_fournis.items():
        setattr(utilisateur, champ, valeur)

    enregistrer_log(
        session, admin.id_utilisateur, "modification_utilisateur", "utilisateur", id_utilisateur,
        f"Champs modifiés : {', '.join(champs_fournis.keys())}",
    )
    session.commit()
    session.refresh(utilisateur)
    return utilisateur


@router.put("/{id_utilisateur}/statut", response_model=UtilisateurReponse)
def activer_desactiver(
    id_utilisateur: int,
    actif: bool = Query(..., description="true = activer, false = désactiver"),
    admin: Utilisateur = Depends(exiger_roles("admin")),
    session: Session = Depends(obtenir_session),
):
    """Active ou désactive un compte (admin uniquement). La désactivation empêche la connexion."""
    if id_utilisateur == admin.id_utilisateur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vous ne pouvez pas désactiver votre propre compte",
        )

    utilisateur = _utilisateur_ou_404(session, id_utilisateur)
    utilisateur.actif = actif

    enregistrer_log(
        session, admin.id_utilisateur,
        "activation_compte" if actif else "desactivation_compte",
        "utilisateur", id_utilisateur, f"Compte {'activé' if actif else 'désactivé'}",
    )
    session.commit()
    session.refresh(utilisateur)
    return utilisateur


@router.delete("/{id_utilisateur}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_utilisateur(
    id_utilisateur: int,
    admin: Utilisateur = Depends(exiger_roles("admin")),
    session: Session = Depends(obtenir_session),
):
    """
    Supprime un utilisateur UNIQUEMENT s'il n'a aucun historique lié.
    Sinon, refuse (il faut le désactiver pour préserver l'intégrité).
    """
    if id_utilisateur == admin.id_utilisateur:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Vous ne pouvez pas supprimer votre propre compte.",
        )

    u = _utilisateur_ou_404(session, id_utilisateur)

    total = (
        _compter(session, Reservation, Reservation.id_client, id_utilisateur)
        + _compter(session, Reservation, Reservation.id_gestionnaire, id_utilisateur)
        + _compter(session, Commande, Commande.id_vendeur, id_utilisateur)
        + _compter(session, Commande, Commande.id_client, id_utilisateur)
        + _compter(session, PointHistorique, PointHistorique.id_client, id_utilisateur)
    )
    if total > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Impossible de supprimer {u.prenom} {u.nom} : "
                f"ce compte a un historique ({total} élément(s) liés). Désactivez-le plutôt."
            ),
        )

    session.delete(u)
    session.commit()
    return None
