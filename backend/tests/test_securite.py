"""Contrôle d'accès par rôle et règles de blocage du workflow de réservation."""
from tests.test_parcours import SUFFIXE, client, en_tetes  # noqa: F401  (fixture réutilisée)


def _client_connecte(prefixe: str) -> dict:
    r = client.post("/auth/inscription", json={
        "nom": "Test", "prenom": prefixe, "email": f"{prefixe}.{SUFFIXE}@test.sn", "mot_de_passe": "secret123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_routes_protegees_sans_jeton():
    for methode, url in [("get", "/reservations"), ("get", "/paiements"), ("get", "/paiements/a-verifier"),
                         ("get", "/utilisateurs"), ("get", "/logs"), ("get", "/demandes-evenements")]:
        assert getattr(client, methode)(url).status_code == 401, url


def test_un_client_ne_peut_pas_gerer(en_tetes):  # noqa: F811
    c = _client_connecte("simple")
    for url in ["/paiements", "/paiements/a-verifier", "/utilisateurs", "/logs", "/demandes-evenements",
                "/evenements/gestion"]:
        assert client.get(url, headers=c).status_code == 403, url
    assert client.put("/reservations/1/valider", headers=c).status_code == 403
    assert client.post("/evenements", headers=c, json={}).status_code in (403, 422)


def test_lecture_publique_des_espaces_et_evenements():
    assert client.get("/espaces").status_code == 200
    assert client.get("/evenements").status_code == 200
    assert client.get("/evenements/999999").status_code == 404


def test_un_client_ne_voit_pas_les_reservations_des_autres(en_tetes):  # noqa: F811
    g = en_tetes["gestionnaire"]
    a, b = _client_connecte("alpha"), _client_connecte("beta")
    id_espace = client.post("/espaces", headers=g, json={
        "nom": f"Salle sec {SUFFIXE}", "type": "salle", "capacite": 4, "prix_jour": 10000}).json()["id_espace"]
    resa = client.post("/reservations", headers=a, json={
        "date_debut": "2032-03-01", "date_fin": "2032-03-01", "type_location": "journee",
        "ids_espaces": [id_espace]}).json()
    id_r = resa["id_reservation"]
    assert client.get(f"/reservations/{id_r}", headers=b).status_code == 403
    assert client.get(f"/paiements/reservation/{id_r}", headers=b).status_code == 403
    assert client.put(f"/reservations/{id_r}/annuler", headers=b, json={"motif_annulation": "x"}).status_code == 403
    assert client.get("/reservations", headers=b).json() == []


def test_reservation_confirmee_bloque_le_creneau(en_tetes):  # noqa: F811
    g = en_tetes["gestionnaire"]
    a, b = _client_connecte("gamma"), _client_connecte("delta")
    id_espace = client.post("/espaces", headers=g, json={
        "nom": f"Salle conf {SUFFIXE}", "type": "salle", "capacite": 4, "prix_jour": 10000,
        "prix_demi_journee": 6000}).json()["id_espace"]
    corps = {"date_debut": "2032-04-01", "date_fin": "2032-04-01", "type_location": "demi_journee",
             "creneau": "matin", "ids_espaces": [id_espace]}
    id_r = client.post("/reservations", headers=a, json=corps).json()["id_reservation"]
    assert client.put(f"/reservations/{id_r}/valider", headers=g).json()["statut"] == "validee"
    ttc = 7080  # 6000 HT + 18 %
    assert client.post("/paiements", headers=g, json={
        "id_reservation": id_r, "montant": round(ttc * 0.6), "mode_paiement": "especes",
        "type_paiement": "acompte"}).status_code == 201
    assert client.get(f"/reservations/{id_r}", headers=a).json()["statut"] == "confirmee"
    # le même créneau est refusé à un autre client, l'après-midi reste libre
    assert client.post("/reservations", headers=b, json=corps).status_code == 409
    assert client.post("/reservations", headers=b, json={**corps, "creneau": "apres_midi"}).status_code == 201
    # une réservation confirmée ne peut pas être annulée par le client
    assert client.put(f"/reservations/{id_r}/annuler", headers=a, json={"motif_annulation": "x"}).status_code == 409
