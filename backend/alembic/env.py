"""Environnement Alembic : branche les migrations sur les modèles SQLAlchemy de l'application."""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.base_de_donnees import Base
from app.configuration import configuration
import app.modeles  # noqa: F401  (enregistre toutes les tables dans Base.metadata)

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
URL = configuration.url_sqlalchemy


def run_migrations_offline() -> None:
    """Génère le SQL sans se connecter (alembic upgrade head --sql)."""
    context.configure(url=URL, target_metadata=target_metadata, literal_binds=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    moteur = create_engine(URL, poolclass=pool.NullPool)
    with moteur.connect() as connexion:
        context.configure(connection=connexion, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
