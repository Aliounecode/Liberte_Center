"""
Schémas Pydantic pour le journal d'audit (logs admin).
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class LogReponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_log: int
    id_utilisateur: Optional[int] = None
    nom_utilisateur: Optional[str] = None  # joint depuis utilisateurs
    action: str
    cible_type: Optional[str] = None
    cible_id: Optional[int] = None
    details: Optional[str] = None
    date_action: Optional[datetime] = None