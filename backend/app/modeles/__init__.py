"""
Import de tous les modèles : indispensable pour qu'Alembic (autogenerate)
et SQLAlchemy connaissent l'ensemble des tables.
"""
from app.modeles.utilisateur import Utilisateur
from app.modeles.espace import Espace
from app.modeles.reservation import Reservation, reservations_espaces
from app.modeles.paiement import Paiement
from app.modeles.produit_menu import ProduitMenu
from app.modeles.commande import Commande, CommandeProduit
from app.modeles.log_admin import LogAdmin
from app.modeles.point_historique import PointHistorique
from app.modeles.evenement import Evenement, InscriptionEvenement, DemandeEvenement

__all__ = [
    "Utilisateur", "Espace", "Reservation", "reservations_espaces", "Paiement",
    "ProduitMenu", "Commande", "CommandeProduit", "LogAdmin", "PointHistorique",
    "Evenement", "InscriptionEvenement", "DemandeEvenement",
]
