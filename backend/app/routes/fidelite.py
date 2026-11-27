from fastapi import APIRouter, Depends, HTTPException, status
from app.base_de_donnees import obtenir_connexion
from app.securite import utilisateur_courant, exiger_roles
from app.fidelite import determiner_niveau

router = APIRouter(prefix="/fidelite", tags=["Fidélité"])


@router.get("/mes-points")
def mes_points(
    utilisateur: dict = Depends(utilisateur_courant),
    conn=Depends(obtenir_connexion),
):
    """Le client consulte ses propres points et son niveau."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT points_fidelite FROM utilisateurs WHERE id_utilisateur = %s",
            (utilisateur["id_utilisateur"],),
        )
        row = cur.fetchone()
        points = row["points_fidelite"] if row else 0

        # Historique
        cur.execute(
            """
            SELECT points, motif, date_attribution
            FROM points_historique
            WHERE id_client = %s
            ORDER BY date_attribution DESC
            LIMIT 20
            """,
            (utilisateur["id_utilisateur"],),
        )
        historique = cur.fetchall()

    niveau = determiner_niveau(points)
    return {
        "points": points,
        "niveau": niveau,
        "historique": [
            {
                "points": h["points"],
                "motif": h["motif"],
                "date": h["date_attribution"].isoformat() if h["date_attribution"] else None,
            }
            for h in historique
        ],
    }


@router.get(
    "/clients",
    dependencies=[Depends(exiger_roles("gestionnaire", "admin"))],
)
def classement_clients(conn=Depends(obtenir_connexion)):
    """Le gestionnaire voit le classement des clients par points."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id_utilisateur, prenom, nom, points_fidelite
            FROM utilisateurs
            WHERE role = 'client'
            ORDER BY points_fidelite DESC
            """
        )
        clients = cur.fetchall()

    resultat = []
    for c in clients:
        niveau = determiner_niveau(c["points_fidelite"])
        resultat.append({
            "id_utilisateur": c["id_utilisateur"],
            "prenom": c["prenom"],
            "nom": c["nom"],
            "points": c["points_fidelite"],
            "niveau": niveau["nom"],
        })
    return {"clients": resultat}