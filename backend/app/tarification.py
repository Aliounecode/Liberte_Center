"""
Créneaux horaires et TVA des locations d'espaces.

Les prix enregistrés sur les espaces sont HORS TAXES (HT).
Le client paie le TTC = HT + TVA (18 %). Montants en FCFA, arrondis à l'unité.
"""
from datetime import time
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

TAUX_TVA = Decimal("0.18")

# (heure de début, heure de fin) de chaque créneau
HORAIRES = {
    "journee": (time(9, 0), time(18, 0)),     # journée entière : 09h – 18h
    "matin": (time(9, 0), time(13, 0)),       # demi-journée du matin : 09h – 13h
    "apres_midi": (time(14, 0), time(18, 0)),  # demi-journée de l'après-midi : 14h – 18h
}


def creneau_effectif(type_location: str, creneau: Optional[str]) -> str:
    """Journée et mois occupent 09h–18h ; la demi-journée dépend du créneau choisi."""
    if type_location == "demi_journee":
        if creneau not in ("matin", "apres_midi"):
            raise ValueError("Précisez le créneau : « matin » (09h–13h) ou « apres_midi » (14h–18h)")
        return creneau
    return "journee"


def horaires(type_location: str, creneau: Optional[str]) -> tuple[time, time]:
    return HORAIRES[creneau_effectif(type_location, creneau)]


def _arrondir(valeur: Decimal) -> Decimal:
    return valeur.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def calculer_ttc(montant_ht: float) -> tuple[float, float, float]:
    """Retourne (HT, TVA, TTC) pour un montant HT."""
    ht = _arrondir(Decimal(str(montant_ht)))
    tva = _arrondir(ht * TAUX_TVA)
    return float(ht), float(tva), float(ht + tva)


def prix_ttc(prix_ht: Optional[float]) -> Optional[float]:
    return None if prix_ht is None else calculer_ttc(prix_ht)[2]
