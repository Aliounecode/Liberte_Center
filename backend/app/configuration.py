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

    @property
    def origines_cors(self) -> list[str]:
        """Transforme la chaîne CORS_ORIGINS en liste d'origines."""
        return [origine.strip() for origine in self.CORS_ORIGINS.split(",")]


# Instance unique partagée dans toute l'application
configuration = Configuration()