"""
Connexion à PostgreSQL via SQLAlchemy 2.0 (pilote psycopg v3).
Fournit : le moteur, la fabrique de sessions, la classe de base des modèles
et la dépendance FastAPI `obtenir_session`.
"""
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.configuration import configuration

# pool_pre_ping : évite les connexions mortes (Supabase / Render ferment les inactives)
moteur = create_engine(
    configuration.url_sqlalchemy,
    pool_size=5,
    max_overflow=5,
    pool_pre_ping=True,
    # Compatible avec les poolers PgBouncer en mode « transaction » (Supabase, port 6543) :
    # psycopg v3 ne doit pas préparer les requêtes côté serveur.
    connect_args={"prepare_threshold": None},
)

FabriqueSession = sessionmaker(bind=moteur, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Classe de base de tous les modèles SQLAlchemy."""


def obtenir_session() -> Iterator[Session]:
    """
    Dépendance FastAPI : une session par requête, fermée automatiquement.
    Les routes appellent `session.commit()` explicitement ; en cas d'exception,
    la transaction en cours est annulée à la fermeture.

    Usage :
        @router.get("/exemple")
        def exemple(session: Session = Depends(obtenir_session)):
            ...
    """
    with FabriqueSession() as session:
        yield session
