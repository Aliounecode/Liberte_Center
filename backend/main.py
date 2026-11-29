"""
Point d'entrée de l'API Liberté Center.
Système d'information pour espace de coworking + restaurant Café L'Envol.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.configuration import configuration
from sqlalchemy import text

from app.base_de_donnees import moteur
from app.routes import (
    auth, espaces, reservations, paiements, produits, commandes,
    utilisateurs, logs, dashboard, statistiques, fidelite, evenements, demandes_evenements,
)


@asynccontextmanager
async def cycle_de_vie(app: FastAPI):
    """Vérifie la connexion à la base au démarrage, libère le pool à l'arrêt."""
    try:
        with moteur.connect() as connexion:
            connexion.execute(text("SELECT 1"))
        print("✅ Base de données connectée")
    except Exception as e:
        print(f"❌ Impossible de se connecter à la base de données : {e}")
        print("   Vérifie que PostgreSQL tourne et que DATABASE_URL est correct dans .env")
    yield
    moteur.dispose()


app = FastAPI(
    title="Liberté Center API",
    description="API du système d'information de l'espace de coworking Liberté Center",
    version="2.0.0",
    lifespan=cycle_de_vie,
)

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=configuration.origines_cors,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Routes de base ---
@app.get("/", tags=["Racine"])
def racine():
    """Point d'entrée de l'API."""
    return {
        "application": "Liberté Center API",
        "version": "2.0.0",
        "statut": "en ligne",
    }


@app.get("/sante", tags=["Santé"])
def verifier_sante():
    """
    Vérifie que l'API et la base de données répondent.
    Utile pour le monitoring et les tests de déploiement.
    """
    try:
        with moteur.connect() as connexion:
            connexion.execute(text("SELECT 1"))
        return {"statut": "ok", "base_de_donnees": "connectée"}
    except Exception as e:
        return {"statut": "erreur", "base_de_donnees": "indisponible", "detail": str(e)}


# --- Enregistrement des routers ---
app.include_router(auth.router)
app.include_router(espaces.router)
app.include_router(reservations.router)
app.include_router(paiements.router)
app.include_router(produits.router)
app.include_router(commandes.router)
app.include_router(utilisateurs.router)
app.include_router(logs.router)
app.include_router(dashboard.router)
app.include_router(statistiques.router)
app.include_router(fidelite.router)
app.include_router(evenements.router)
app.include_router(demandes_evenements.router)
