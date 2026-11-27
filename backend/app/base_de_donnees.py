"""
Connexion à la base de données PostgreSQL via psycopg v3.
Utilise un pool de connexions pour de meilleures performances.
"""
from psycopg_pool import ConnectionPool # type: ignore
from psycopg.rows import dict_row # type: ignore

from app.configuration import configuration


# psycopg v3 attend une URL au format "postgresql://" et non "postgresql+psycopg://"
# (le suffixe +psycopg est une convention SQLAlchemy). On le retire ici.
_url_psycopg = configuration.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")

# Pool de connexions partagé.
# open=False : on ouvre explicitement au démarrage de l'app (voir main.py)
# pour pouvoir afficher un message d'erreur clair si la base est injoignable.
pool = ConnectionPool(
    conninfo=_url_psycopg,
    min_size=1,
    max_size=10,
    open=False,
    kwargs={"row_factory": dict_row},  # chaque ligne retournée sous forme de dictionnaire
)


def obtenir_connexion():
    """
    Dépendance FastAPI : fournit une connexion du pool.
    La connexion est automatiquement rendue au pool après usage.

    Usage dans une route :
        @router.get("/exemple")
        def exemple(conn = Depends(obtenir_connexion)):
            with conn.cursor() as cur:
                cur.execute("SELECT ...")
    """
    with pool.connection() as conn:
        yield conn