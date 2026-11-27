"""
Utilitaire de journalisation des actions sensibles (audit).
"""
from typing import Optional


def enregistrer_log(
    conn,
    id_utilisateur: Optional[int],
    action: str,
    cible_type: Optional[str] = None,
    cible_id: Optional[int] = None,
    details: Optional[str] = None,
):
    """
    Enregistre une action dans le journal d'audit.
    À appeler dans la même transaction que l'action concernée.
    Ne fait pas de commit : c'est l'appelant qui commit.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO logs_admin (id_utilisateur, action, cible_type, cible_id, details)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (id_utilisateur, action, cible_type, cible_id, details),
        )