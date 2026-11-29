from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_session
from app.fidelite import determiner_niveau
from app.modeles.point_historique import PointHistorique
from app.modeles.utilisateur import Utilisateur
from app.securite import exiger_roles, utilisateur_courant

router = APIRouter(prefix="/fidelite", tags=["Fidélité"])


@router.get("/mes-points")
def mes_points(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(obtenir_session),
):
    """Le client consulte ses propres points et son niveau."""
    session.refresh(utilisateur)
    points = utilisateur.points_fidelite or 0

    historique = session.scalars(
        select(PointHistorique)
        .where(PointHistorique.id_client == utilisateur.id_utilisateur)
        .order_by(PointHistorique.date_attribution.desc())
        .limit(20)
    ).all()

    return {
        "points": points,
        "niveau": determiner_niveau(points),
        "historique": [
            {
                "points": h.points,
                "motif": h.motif,
                "date": h.date_attribution.isoformat() if h.date_attribution else None,
            }
            for h in historique
        ],
    }


@router.get("/clients", dependencies=[Depends(exiger_roles("gestionnaire", "admin"))])
def classement_clients(session: Session = Depends(obtenir_session)):
    """Le gestionnaire voit le classement des clients par points."""
    clients = session.scalars(
        select(Utilisateur).where(Utilisateur.role == "client").order_by(Utilisateur.points_fidelite.desc())
    ).all()

    return {
        "clients": [
            {
                "id_utilisateur": c.id_utilisateur,
                "prenom": c.prenom,
                "nom": c.nom,
                "points": c.points_fidelite,
                "niveau": determiner_niveau(c.points_fidelite)["nom"],
            }
            for c in clients
        ]
    }
