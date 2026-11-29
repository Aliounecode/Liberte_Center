"""
Téléversement d'images vers Cloudinary.

- Validation du type (JPEG, PNG, WebP) et de la taille.
- Redimensionnement/optimisation côté Cloudinary (f_auto, q_auto, limite 1600 px).
- Le `public_id` est conservé en base pour pouvoir remplacer / supprimer l'image.
"""
from dataclasses import dataclass
from typing import Optional

import cloudinary
import cloudinary.uploader
from fastapi import HTTPException, UploadFile, status

from app.configuration import configuration

TYPES_ACCEPTES = {"image/jpeg", "image/png", "image/webp"}

if configuration.cloudinary_actif:
    cloudinary.config(
        cloud_name=configuration.CLOUDINARY_CLOUD_NAME,
        api_key=configuration.CLOUDINARY_API_KEY,
        api_secret=configuration.CLOUDINARY_API_SECRET,
        secure=True,
    )


@dataclass
class ImageTeleversee:
    url: str
    public_id: str


def televerser_image(fichier: UploadFile, sous_dossier: str) -> ImageTeleversee:
    """Envoie l'image sur Cloudinary et retourne son URL sécurisée + public_id."""
    if not configuration.cloudinary_actif:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Stockage d'images non configuré (variables CLOUDINARY_* manquantes)",
        )
    if fichier.content_type not in TYPES_ACCEPTES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Format non supporté. Utilisez JPEG, PNG ou WebP.",
        )

    contenu = fichier.file.read()
    taille_max = configuration.TAILLE_MAX_IMAGE_MO * 1024 * 1024
    if len(contenu) > taille_max:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image trop lourde (maximum {configuration.TAILLE_MAX_IMAGE_MO} Mo).",
        )
    if not contenu:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Fichier vide.")

    try:
        resultat = cloudinary.uploader.upload(
            contenu,
            folder=f"{configuration.CLOUDINARY_DOSSIER}/{sous_dossier}",
            resource_type="image",
            transformation=[{"width": 1600, "height": 1600, "crop": "limit"}],
            quality="auto",
            fetch_format="auto",
        )
    except Exception as erreur:  # erreurs réseau / authentification Cloudinary
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Échec du téléversement vers Cloudinary : {erreur}",
        )
    return ImageTeleversee(url=resultat["secure_url"], public_id=resultat["public_id"])


def supprimer_image(public_id: Optional[str]) -> None:
    """Supprime une image Cloudinary. N'échoue jamais : un reste orphelin n'est pas bloquant."""
    if not public_id or not configuration.cloudinary_actif:
        return
    try:
        cloudinary.uploader.destroy(public_id, invalidate=True)
    except Exception:
        pass
