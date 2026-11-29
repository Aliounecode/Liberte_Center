"""
Utilitaire de journalisation des actions sensibles (audit).
"""
from typing import Optional

from sqlalchemy.orm import Session

from app.modeles.log_admin import LogAdmin


def enregistrer_log(
    session: Session,
    id_utilisateur: Optional[int],
    action: str,
    cible_type: Optional[str] = None,
    cible_id: Optional[int] = None,
    details: Optional[str] = None,
) -> None:
    """
    Ajoute une entrée au journal d'audit dans la session courante.
    Ne commit pas : l'appelant commit, pour rester dans la même transaction que l'action.
    """
    session.add(
        LogAdmin(
            id_utilisateur=id_utilisateur,
            action=action,
            cible_type=cible_type,
            cible_id=cible_id,
            details=details,
        )
    )
