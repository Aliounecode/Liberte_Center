"""
Test de bout en bout sur une base PostgreSQL de test (migrée avec Alembic).
Lancer : pytest -q   (DATABASE_URL doit pointer vers une base de TEST, jamais la production)
"""
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.base_de_donnees import FabriqueSession
from app.modeles.utilisateur import Utilisateur
from app.securite import hacher_mot_de_passe
from main import app

client = TestClient(app)
SUFFIXE = uuid.uuid4().hex[:6]


def _creer_compte(role: str) -> dict:
    email = f"{role}.{SUFFIXE}@test.sn"
    with FabriqueSession() as s:
        if s.scalar(select(Utilisateur).where(Utilisateur.email == email)) is None:
            s.add(Utilisateur(nom="Test", prenom=role.capitalize(), email=email,
                              mot_de_passe=hacher_mot_de_passe("secret123"), role=role))
            s.commit()
    r = client.post("/auth/login", data={"username": email, "password": "secret123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def en_tetes():
    return {role: _creer_compte(role) for role in ("admin", "gestionnaire", "vendeur")}


def test_sante():
    assert client.get("/sante").json()["statut"] == "ok"


def test_parcours_coworking(en_tetes):
    g = en_tetes["gestionnaire"]
    # inscription d'un client
    r = client.post("/auth/inscription", json={
        "nom": "Diop", "prenom": "Awa", "email": f"awa.{SUFFIXE}@test.sn", "mot_de_passe": "secret123"})
    assert r.status_code == 201
    h_client = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.post("/auth/inscription", json={
        "nom": "Diop", "prenom": "Awa", "email": f"awa.{SUFFIXE}@test.sn", "mot_de_passe": "secret123"}).status_code == 409

    # espace
    r = client.post("/espaces", headers=g, json={
        "nom": f"Salle {SUFFIXE}", "type": "salle_reunion", "capacite": 8, "prix_jour": 20000, "prix_demi_journee": 12000})
    assert r.status_code == 201
    id_espace = r.json()["id_espace"]
    assert client.post("/espaces", headers=h_client, json={"nom": "X", "type": "y", "capacite": 1, "prix_jour": 1}).status_code == 403
    assert client.post(f"/espaces/{id_espace}/photo", headers=g, files={"fichier": ("a.png", b"x", "image/png")}).status_code == 503  # Cloudinary non configuré

    assert r.json()["prix_jour_ttc"] == 23600 and r.json()["prix_demi_journee_ttc"] == 14160  # TVA 18 %

    # réservation client : 2 jours -> 40 000 HT + 7 200 TVA = 47 200 TTC, acompte 60 % = 28 320
    corps = {"date_debut": "2030-01-10", "date_fin": "2030-01-11", "type_location": "journee", "ids_espaces": [id_espace]}
    r = client.post("/reservations", headers=h_client, json=corps)
    assert r.status_code == 201, r.text
    resa = r.json()
    assert (resa["montant_ht"], resa["montant_tva"], resa["montant_total"]) == (40000, 7200, 47200)
    assert resa["montant_acompte"] == 28320
    assert (resa["heure_debut"], resa["heure_fin"], resa["creneau"]) == ("09:00:00", "18:00:00", None)
    assert resa["espaces"][0]["id_espace"] == id_espace
    # conflit
    assert client.post("/reservations", headers=h_client, json=corps).status_code == 409
    # type mois sans tarif
    assert client.post("/reservations", headers=h_client, json={**corps, "type_location": "mois"}).status_code == 400

    # paiement solde interdit avant validation, acompte OK
    id_r = resa["id_reservation"]
    assert client.post("/paiements", headers=g, json={"id_reservation": id_r, "montant": 47200, "mode_paiement": "wave", "type_paiement": "solde"}).status_code == 409
    assert client.post("/paiements", headers=g, json={"id_reservation": id_r, "montant": 28320, "mode_paiement": "wave", "type_paiement": "acompte"}).status_code == 201
    assert client.put(f"/reservations/{id_r}/valider", headers=g).json()["statut"] == "confirmee"  # acompte déjà vérifié
    # dépassement refusé puis solde -> points de fidélité (47 pts)
    assert client.post("/paiements", headers=g, json={"id_reservation": id_r, "montant": 99999, "mode_paiement": "wave", "type_paiement": "solde"}).status_code == 409
    assert client.post("/paiements", headers=g, json={"id_reservation": id_r, "montant": 18880, "mode_paiement": "especes", "type_paiement": "solde"}).status_code == 201
    etat = client.get(f"/paiements/reservation/{id_r}", headers=h_client).json()
    assert etat["est_solde"] and etat["montant_restant"] == 0 and len(etat["paiements"]) == 2
    pts = client.get("/fidelite/mes-points", headers=h_client).json()
    assert pts["points"] == 47 and pts["niveau"]["cle"] == "membre"

    # créneaux : matin 09-13 et après-midi 14-18 cohabitent, la journée entière chevauche les deux
    demi = {"date_debut": "2030-02-01", "date_fin": "2030-02-01", "type_location": "demi_journee", "ids_espaces": [id_espace]}
    assert client.post("/reservations", headers=h_client, json=demi).status_code == 422  # créneau manquant
    matin = client.post("/reservations", headers=h_client, json={**demi, "creneau": "matin"})
    assert matin.status_code == 201, matin.text
    assert (matin.json()["heure_debut"], matin.json()["heure_fin"]) == ("09:00:00", "13:00:00")
    assert (matin.json()["montant_ht"], matin.json()["montant_tva"], matin.json()["montant_total"]) == (12000, 2160, 14160)
    assert client.post("/reservations", headers=h_client, json={**demi, "creneau": "matin"}).status_code == 409
    aprem = client.post("/reservations", headers=h_client, json={**demi, "creneau": "apres_midi"})
    assert aprem.status_code == 201 and aprem.json()["heure_debut"] == "14:00:00"
    entiere = {**demi, "type_location": "journee"}
    assert client.post("/reservations", headers=h_client, json=entiere).status_code == 409
    devis = client.get("/reservations/devis", params={"ids_espaces": id_espace, "type_location": "journee",
                       "date_debut": "2030-03-01", "date_fin": "2030-03-01"}).json()
    assert (devis["montant_ht"], devis["montant_tva"], devis["montant_ttc"]) == (20000, 3600, 23600)

    # liste côté client + suppression espace protégée
    assert len(client.get("/reservations", headers=h_client).json()) == 3
    assert client.delete(f"/espaces/{id_espace}", headers=g).status_code == 409
    assert client.get("/dashboard/statistiques", headers=g).status_code == 200
    assert client.get("/statistiques/espaces", headers=g).status_code == 200
    assert client.get("/statistiques/activite", headers=g).status_code == 200
    assert client.get("/statistiques/activite-jour?jour=2030-01-01", headers=g).status_code == 200


def test_parcours_restaurant(en_tetes):
    v = en_tetes["vendeur"]
    r = client.post("/produits", headers=v, json={"nom": f"Café {SUFFIXE}", "prix": 1500, "categorie": "boissons", "stock_actuel": 5})
    assert r.status_code == 201
    id_p = r.json()["id_produit"]

    r = client.post("/commandes", headers=v, json={"lignes": [{"id_produit": id_p, "quantite": 2}, {"id_produit": id_p, "quantite": 1}]})
    assert r.status_code == 201, r.text
    cmd = r.json()
    assert cmd["montant_total"] == 4500 and cmd["lignes"][0]["quantite"] == 3
    assert client.get(f"/produits/{id_p}").json()["stock_actuel"] == 2
    # réapprovisionnement
    assert client.put(f"/produits/{id_p}/reapprovisionner?quantite=10", headers=v).json()["stock_actuel"] == 12
    assert client.put(f"/produits/{id_p}/reapprovisionner?quantite=0", headers=v).status_code == 422
    assert client.put(f"/produits/{id_p}/reapprovisionner?quantite=5", headers=en_tetes["gestionnaire"]).status_code == 403
    # stock insuffisant
    assert client.post("/commandes", headers=v, json={"lignes": [{"id_produit": id_p, "quantite": 13}]}).status_code == 409
    # statuts
    assert client.put(f"/commandes/{cmd['id_commande']}/statut", headers=v, json={"statut": "servie"}).json()["statut"] == "servie"
    assert client.put(f"/commandes/{cmd['id_commande']}/statut", headers=v, json={"statut": "prete"}).status_code == 409
    # suppression refusée (FK) puis OK pour un produit jamais vendu
    assert client.delete(f"/produits/{id_p}", headers=v).status_code == 409
    id_neuf = client.post("/produits", headers=v, json={"nom": f"Jus {SUFFIXE}", "prix": 1000, "categorie": "boissons"}).json()["id_produit"]
    assert client.delete(f"/produits/{id_neuf}", headers=v).status_code == 204
    assert "boissons" in client.get("/produits/categories").json()


def test_admin_utilisateurs_et_logs(en_tetes):
    a = en_tetes["admin"]
    r = client.post("/utilisateurs", headers=a, json={
        "nom": "Fall", "prenom": "Moussa", "email": f"fall.{SUFFIXE}@test.sn", "mot_de_passe": "secret123", "role": "vendeur"})
    assert r.status_code == 201
    id_u = r.json()["id_utilisateur"]
    assert client.put(f"/utilisateurs/{id_u}", headers=a, json={"telephone": "771234567"}).json()["telephone"] == "771234567"
    assert client.put(f"/utilisateurs/{id_u}/statut?actif=false", headers=a).json()["actif"] is False
    assert client.get(f"/utilisateurs/{id_u}", headers=a).json()["nb_reservations"] == 0
    logs = client.get("/logs?limite=5", headers=a).json()
    assert logs and logs[0]["nom_utilisateur"]
    assert client.delete(f"/utilisateurs/{id_u}", headers=a).status_code == 204
    assert client.get("/logs", headers=en_tetes["vendeur"]).status_code == 403


def test_photo_espace_cloudinary_simule(en_tetes, monkeypatch):
    """Remplacement de photo : la nouvelle est enregistrée, l'ancienne supprimée de Cloudinary."""
    from app.routes import espaces as routes_espaces
    from app.televersement import ImageTeleversee

    supprimees = []
    compteur = iter(range(1, 10))
    monkeypatch.setattr(routes_espaces, "televerser_image",
                        lambda f, d: ImageTeleversee(url=f"https://res.cloudinary.com/x/{next(compteur)}.jpg", public_id=f"liberte_center/espaces/{next(compteur)}"))
    monkeypatch.setattr(routes_espaces, "supprimer_image", lambda pid: pid and supprimees.append(pid))

    g = en_tetes["gestionnaire"]
    id_e = client.post("/espaces", headers=g, json={"nom": f"Photo {SUFFIXE}", "type": "bureau", "capacite": 2, "prix_jour": 5000}).json()["id_espace"]
    fichier = {"fichier": ("a.jpg", b"fake", "image/jpeg")}

    premiere = client.post(f"/espaces/{id_e}/photo", headers=g, files=fichier).json()
    assert premiere["photo_url"].startswith("https://res.cloudinary.com/")
    seconde = client.post(f"/espaces/{id_e}/photo", headers=g, files=fichier).json()
    assert seconde["photo_url"] != premiere["photo_url"] and len(supprimees) == 1
    assert client.delete(f"/espaces/{id_e}/photo", headers=g).json()["photo_url"] is None
    assert len(supprimees) == 2


def test_evenements_et_demandes(en_tetes):
    from datetime import datetime, timedelta, date

    g, maintenant = en_tetes["gestionnaire"], datetime.now()

    def creer(titre, debut, fin, **extra):
        r = client.post("/evenements", headers=g, json={
            "titre": titre, "type": "atelier_creatif", "date_debut": debut.isoformat(),
            "date_fin": fin.isoformat(), **extra})
        assert r.status_code == 201, r.text
        return r.json()

    futur = creer(f"Atelier {SUFFIXE}", maintenant + timedelta(days=3), maintenant + timedelta(days=3, hours=3),
                  places_max=3, modalites="Apportez votre ordinateur")
    passe = creer(f"Ancien {SUFFIXE}", maintenant - timedelta(days=5), maintenant - timedelta(days=5) + timedelta(hours=2))
    cache = creer(f"Brouillon {SUFFIXE}", maintenant + timedelta(days=9), maintenant + timedelta(days=9, hours=1), publie=False)
    assert futur["statut"] == "a_venir" and passe["statut"] == "terminee"

    # Public (sans jeton) : brouillon invisible, statuts calculés
    publics = {e["id_evenement"]: e for e in client.get("/evenements").json()}
    assert futur["id_evenement"] in publics and cache["id_evenement"] not in publics
    assert publics[passe["id_evenement"]]["statut"] == "terminee"
    assert client.get(f"/evenements/{cache['id_evenement']}").status_code == 404

    # Inscriptions : places contrôlées, terminé refusé
    url = f"/evenements/{futur['id_evenement']}/inscriptions"
    assert client.post(url, json={"nom": "Awa", "telephone": "770000000", "nb_places": 2}).status_code == 201
    assert client.post(url, json={"nom": "Moussa", "telephone": "770000001", "nb_places": 2}).status_code == 409
    assert client.post(url, json={"nom": "Moussa", "telephone": "770000001", "nb_places": 1}).status_code == 201
    assert client.post(url, json={"nom": "Fatou", "telephone": "770000002"}).json()["detail"] == "Événement complet"
    assert client.get(f"/evenements/{futur['id_evenement']}").json()["places_restantes"] == 0
    assert client.post(f"/evenements/{passe['id_evenement']}/inscriptions",
                       json={"nom": "Awa", "telephone": "770000000"}).status_code == 409
    assert client.get(url).status_code == 401
    assert len(client.get(url, headers=g).json()) == 2

    # Demande sur mesure : client -> direction
    email = f"client.{SUFFIXE}@test.sn"
    with FabriqueSession() as s:
        s.add(Utilisateur(nom="Diop", prenom="Client", email=email,
                          mot_de_passe=hacher_mot_de_passe("secret123"), role="client"))
        s.commit()
    jeton = client.post("/auth/login", data={"username": email, "password": "secret123"}).json()["access_token"]
    c = {"Authorization": f"Bearer {jeton}"}
    corps = {"titre": "Soirée VR", "type": "experience_vr", "description": "Découverte de la réalité virtuelle",
             "date_souhaitee": (date.today() + timedelta(days=20)).isoformat(), "nb_invites": 15,
             "telephone": "770000009", "heure_debut": "18:00", "heure_fin": "22:00"}
    assert client.post("/demandes-evenements", headers=g, json=corps).status_code == 403
    assert client.post("/demandes-evenements", headers=c, json={**corps, "date_souhaitee": "2020-01-01"}).status_code == 422
    demande = client.post("/demandes-evenements", headers=c, json=corps)
    assert demande.status_code == 201, demande.text
    id_d = demande.json()["id_demande"]
    assert [d["id_demande"] for d in client.get("/demandes-evenements/mes-demandes", headers=c).json()] == [id_d]
    assert client.get("/demandes-evenements", headers=c).status_code == 403

    dispo = client.get(f"/demandes-evenements/{id_d}/disponibilite", headers=g)
    assert dispo.status_code == 200 and "espaces" in dispo.json()
    assert client.put(f"/demandes-evenements/{id_d}/traiter", headers=g, json={"statut": "refusee"}).status_code == 422
    ok = client.put(f"/demandes-evenements/{id_d}/traiter", headers=g,
                    json={"statut": "acceptee", "montant_propose": 150000, "reponse_direction": "Avec plaisir"})
    assert ok.status_code == 200 and ok.json()["statut"] == "acceptee"
    assert client.put(f"/demandes-evenements/{id_d}/annuler", headers=c).status_code == 409


def test_workflow_paiement_mobile(en_tetes):
    g = en_tetes["gestionnaire"]
    r = client.post("/auth/inscription", json={
        "nom": "Ndiaye", "prenom": "Moussa", "email": f"moussa.{SUFFIXE}@test.sn", "mot_de_passe": "secret123"})
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    id_espace = client.post("/espaces", headers=g, json={
        "nom": f"Bureau {SUFFIXE}", "type": "bureau", "capacite": 2, "prix_jour": 20000}).json()["id_espace"]
    resa = client.post("/reservations", headers=h, json={
        "date_debut": "2031-05-05", "date_fin": "2031-05-05", "type_location": "journee", "ids_espaces": [id_espace]}).json()
    id_r = resa["id_reservation"]
    assert resa["montant_total"] == 23600
    declaration = {"id_reservation": id_r, "montant": 14160, "mode_paiement": "wave",
                   "type_paiement": "acompte", "reference": f"tx{SUFFIXE}", "telephone_payeur": "771112233"}

    # moyens de paiement avec le numéro du gérant ; déclaration impossible avant validation
    assert {m["mode_paiement"] for m in client.get("/paiements/moyens", headers=h).json()} == {"wave", "orange_money"}
    assert client.post("/paiements/declarer", headers=h, json=declaration).status_code == 409
    assert client.put(f"/reservations/{id_r}/valider", headers=g).json()["statut"] == "validee"

    # déclaration : montant plafonné, référence unique, rôle client uniquement
    assert client.post("/paiements/declarer", headers=h, json={**declaration, "montant": 99999}).status_code == 409
    assert client.post("/paiements/declarer", headers=g, json=declaration).status_code == 403
    p1 = client.post("/paiements/declarer", headers=h, json=declaration)
    assert p1.status_code == 201 and p1.json()["statut"] == "en_verification" and p1.json()["reference"] == f"tx{SUFFIXE}".upper()
    assert client.post("/paiements/declarer", headers=h, json=declaration).status_code == 409
    etat = client.get(f"/paiements/reservation/{id_r}", headers=h).json()
    assert etat["montant_paye"] == 0 and etat["montant_en_verification"] == 14160 and not etat["acompte_verse"]

    # vérification par le gestionnaire : refus motivé, puis la même référence peut être redéclarée
    id_p = p1.json()["id_paiement"]
    assert client.put(f"/paiements/{id_p}/verifier", headers=h, json={"accepte": True}).status_code == 403
    assert client.put(f"/paiements/{id_p}/verifier", headers=g, json={"accepte": False}).status_code == 422
    assert any(p["id_paiement"] == id_p for p in client.get("/paiements/a-verifier", headers=g).json())
    refus = client.put(f"/paiements/{id_p}/verifier", headers=g, json={"accepte": False, "motif_rejet": "Transaction introuvable"})
    assert refus.json()["statut"] == "rejete"
    assert client.get(f"/reservations/{id_r}", headers=h).json()["statut"] == "validee"
    p2 = client.post("/paiements/declarer", headers=h, json=declaration).json()

    # acceptation de l'acompte -> réservation confirmée
    ok = client.put(f"/paiements/{p2['id_paiement']}/verifier", headers=g, json={"accepte": True})
    assert ok.json()["statut"] == "confirme"
    assert client.put(f"/paiements/{p2['id_paiement']}/verifier", headers=g, json={"accepte": True}).status_code == 409
    assert client.get(f"/reservations/{id_r}", headers=h).json()["statut"] == "confirmee"
    assert client.get(f"/paiements/reservation/{id_r}", headers=h).json()["acompte_verse"] is True

    # solde en Orange Money -> soldée, points de fidélité attribués
    solde = client.post("/paiements/declarer", headers=h, json={
        **declaration, "montant": 9440, "mode_paiement": "orange_money", "type_paiement": "solde", "reference": f"OM{SUFFIXE}"}).json()
    client.put(f"/paiements/{solde['id_paiement']}/verifier", headers=g, json={"accepte": True})
    assert client.get(f"/paiements/reservation/{id_r}", headers=h).json()["est_solde"] is True
    assert client.get("/fidelite/mes-points", headers=h).json()["points"] == 23
    assert client.get("/dashboard/statistiques", headers=g).json()["reservations_confirmees"] >= 1
