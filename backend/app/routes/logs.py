"""
Routes de consultation du journal d'audit (admin uniquement).
"""
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.base_de_donnees import obtenir_connexion
from app.securite import exiger_roles
from app.schemas.log_admin import LogReponse

router = APIRouter(prefix="/logs", tags=["Logs (Admin)"])


@router.get(
    "",
    response_model=list[LogReponse],
    dependencies=[Depends(exiger_roles("admin"))],
)
def lister_logs(
    action: Optional[str] = Query(None, description="Filtrer par type d'action"),
    limite: int = Query(100, ge=1, le=500, description="Nombre maximum de logs à retourner"),
    conn=Depends(obtenir_connexion),
):
    """
    Liste les entrées du journal d'audit, les plus récentes d'abord (admin uniquement).
    Joint le nom de l'utilisateur ayant effectué l'action.
    """
    requete = """
        SELECT l.id_log, l.id_utilisateur,
               (u.prenom || ' ' || u.nom) AS nom_utilisateur,
               l.action, l.cible_type, l.cible_id, l.details, l.date_action
        FROM logs_admin l
        LEFT JOIN utilisateurs u ON u.id_utilisateur = l.id_utilisateur
        WHERE 1=1
    """
    parametres = []
    if action is not None:
        requete += " AND l.action = %s"
        parametres.append(action)
    requete += " ORDER BY l.date_action DESC LIMIT %s"
    parametres.append(limite)

    with conn.cursor() as cur:
        cur.execute(requete, parametres)
        return cur.fetchall()