"""Tests unitaires (sans base de données) : TVA 18 % et créneaux horaires."""
from datetime import time

import pytest

from app.tarification import calculer_ttc, creneau_effectif, horaires, prix_ttc


def test_tva_18_pour_cent():
    assert calculer_ttc(20000) == (20000, 3600, 23600)
    assert calculer_ttc(12000) == (12000, 2160, 14160)
    assert calculer_ttc(1001) == (1001, 180, 1181)  # 180,18 arrondi à l'unité
    assert prix_ttc(None) is None and prix_ttc(15000) == 17700


def test_horaires_des_creneaux():
    assert horaires("journee", None) == (time(9), time(18))
    assert horaires("mois", None) == (time(9), time(18))
    assert horaires("demi_journee", "matin") == (time(9), time(13))
    assert horaires("demi_journee", "apres_midi") == (time(14), time(18))


def test_demi_journee_exige_un_creneau():
    with pytest.raises(ValueError):
        creneau_effectif("demi_journee", None)
    assert creneau_effectif("journee", "matin") == "journee"  # le créneau est ignoré hors demi-journée
