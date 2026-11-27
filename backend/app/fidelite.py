"""Logique du programme de fidélité Envol Rewards."""

# Points gagnés : 1 point par tranche de 1000 FCFA
def calculer_points(montant: float) -> int:
    return int(montant // 1000)


# Détermine le niveau à partir du total de points
def determiner_niveau(points: int) -> dict:
    if points >= 150:
        return {"cle": "ambassadeur", "nom": "Ambassadeur", "reduction": 10, "prochain_seuil": None}
    elif points >= 50:
        return {"cle": "fidele", "nom": "Fidèle", "reduction": 5, "prochain_seuil": 150}
    else:
        return {"cle": "membre", "nom": "Membre", "reduction": 0, "prochain_seuil": 50}