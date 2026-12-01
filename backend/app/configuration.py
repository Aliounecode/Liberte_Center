"""
Configuration centralisée de l'application.
Charge les variables d'environnement depuis le fichier .env
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuration(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Base de données
    DATABASE_URL: str

    # Sécurité JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # CORS
    CORS_ORIGINS: str = "http://localhost:4200"

    # Environnement
    ENVIRONMENT: str = "development"

    # Cloudinary (stockage des images). Si absent, l'upload est désactivé (503).
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_DOSSIER: str = "liberte_center"
    TAILLE_MAX_IMAGE_MO: int = 5

    # Paiement mobile (en attendant les API Wave / Orange Money) : numéro du gérant affiché au client
    NUMERO_WAVE: str = ""
    NUMERO_ORANGE_MONEY: str = ""
    TITULAIRE_PAIEMENT: str = "Liberté Center"

    @property
    def origines_cors(self) -> list[str]:
        """Transforme la chaîne CORS_ORIGINS en liste d'origines."""
        return [origine.strip() for origine in self.CORS_ORIGINS.split(",")]

    @property
    def url_sqlalchemy(self) -> str:
        """Garantit le pilote psycopg v3 quel que soit le format saisi dans .env."""
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+psycopg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def cloudinary_actif(self) -> bool:
        return bool(self.CLOUDINARY_CLOUD_NAME and self.CLOUDINARY_API_KEY and self.CLOUDINARY_API_SECRET)


# Instance unique partagée dans toute l'application
configuration = Configuration()
