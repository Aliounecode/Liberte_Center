"""
Routes de consultation du journal d'audit (admin uniquement).
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.base_de_donnees import obtenir_session
from app.modeles.log_admin import LogAdmin
from app.schemas.log_admin import LogReponse
from app.securite import exiger_roles

router = APIRouter(prefix="/logs", tags=["Logs (Admin)"])


@router.get("", response_model=list[LogReponse], dependencies=[Depends(exiger_roles("admin"))])
def lister_logs(
    action: Optional[str] = Query(None, description="Filtrer par type d'action"),
    limite: int = Query(100, ge=1, le=500, description="Nombre maximum de logs à retourner"),
    session: Session = Depends(obtenir_session),
):
    """
    Liste les entrées du journal d'audit, les plus récentes d'abord (admin uniquement).
    Joint le nom de l'utilisateur ayant effectué l'action.
    """
    requete = select(LogAdmin).options(joinedload(LogAdmin.utilisateur)).order_by(LogAdmin.date_action.desc()).limit(limite)
    if action is not None:
        requete = requete.where(LogAdmin.action == action)

    return [
        LogReponse(
            id_log=l.id_log,
            id_utilisateur=l.id_utilisateur,
            nom_utilisateur=l.utilisateur.nom_complet if l.utilisateur else None,
            action=l.action,
            cible_type=l.cible_type,
            cible_id=l.cible_id,
            details=l.details,
            date_action=l.date_action,
        )
        for l in session.scalars(requete).all()
    ]
