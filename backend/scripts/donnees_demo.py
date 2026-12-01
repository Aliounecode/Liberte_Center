"""
Remplit la base avec des données de démonstration (espaces, menu, comptes, réservations, commandes).

Usage (depuis backend/, venv activé, base migrée) :
    python -m scripts.donnees_demo
Comptes créés (mot de passe : demo1234) :
    admin@demo.sn · gestion@demo.sn · vendeur@demo.sn · client@demo.sn
"""
from datetime import date, time, timedelta

from sqlalchemy import select

from app.base_de_donnees import FabriqueSession
from app.modeles import (
    Commande, CommandeProduit, Espace, Paiement, PointHistorique, ProduitMenu, Reservation, Utilisateur,
)
from app.securite import hacher_mot_de_passe

ESPACES = [
    ("Bureau privé Baobab", "bureau_prive", 2, 15000, 9000, 300000, "Bureau fermé, lumineux, idéal pour la concentration.", "Wi-Fi fibre, Climatisation, Prise réseau"),
    ("Open space Teranga", "open_space", 24, 5000, 3000, 90000, "Grand plateau partagé, ambiance communautaire.", "Wi-Fi fibre, Casiers, Imprimante"),
    ("Salle Gorée", "salle_reunion", 12, 40000, 25000, None, "Salle de réunion équipée pour recevoir vos clients.", "Écran 65 pouces, Visioconférence, Tableau blanc"),
    ("Salle Sahel", "salle_reunion", 6, 25000, 15000, None, "Petite salle de réunion pour vos points d'équipe.", "Écran, Tableau blanc, Climatisation"),
    ("Studio Podcast", "studio", 4, 30000, 18000, None, "Studio insonorisé pour vos enregistrements audio et vidéo.", "Micros, Isolation phonique, Éclairage"),
    ("Salle de conférence Envol", "conference", 60, 120000, 70000, None, "Grande salle modulable pour événements et formations.", "Sonorisation, Vidéoprojecteur, Scène"),
    ("Bureau partagé Lébou", "bureau_partage", 4, 8000, 5000, 150000, "Bureau à quatre pour petites équipes.", "Wi-Fi fibre, Casiers"),
]
PRODUITS = [
    ("Café Touba", "Épicé au djar, servi chaud", 500, "boissons", 80),
    ("Thé à la menthe (attaya)", "Trois services traditionnels", 800, "boissons", 60),
    ("Bissap glacé", "Hibiscus maison, menthe fraîche", 1000, "boissons", 40),
    ("Jus de bouye", "Fruit du baobab", 1200, "boissons", 3),
    ("Sandwich poulet", "Pain frais, poulet mariné, crudités", 2500, "restauration", 25),
    ("Thiéboudienne du jour", "Plat signature du midi", 3500, "restauration", 18),
    ("Croissant au beurre", "Viennoiserie du matin", 700, "pâtisseries", 30),
    ("Fataya poulet", "Chausson croustillant", 500, "pâtisseries", 50),
]


def main() -> None:
    with FabriqueSession() as s:
        if s.scalar(select(Utilisateur.id_utilisateur).where(Utilisateur.email == "admin@demo.sn")):
            print("Données de démonstration déjà présentes.")
            return
        mdp = hacher_mot_de_passe("demo1234")
        comptes = {}
        for email, prenom, nom, role in [
            ("admin@demo.sn", "Awa", "Ndiaye", "admin"), ("gestion@demo.sn", "Moussa", "Fall", "gestionnaire"),
            ("vendeur@demo.sn", "Fatou", "Sow", "vendeur"), ("client@demo.sn", "Alioune", "Diop", "client"),
        ]:
            comptes[role] = Utilisateur(nom=nom, prenom=prenom, email=email, mot_de_passe=mdp, role=role, telephone="771234567")
            s.add(comptes[role])
        s.flush()

        espaces = [Espace(nom=n, type=t, capacite=c, prix_jour=pj, prix_demi_journee=pd, prix_mois=pm, description=d, equipements=eq)
                   for n, t, c, pj, pd, pm, d, eq in ESPACES]
        produits = [ProduitMenu(nom=n, description=d, prix=p, categorie=c, stock_actuel=st, seuil_alerte=5)
                    for n, d, p, c, st in PRODUITS]
        s.add_all(espaces + produits)
        s.flush()

        aujourdhui = date.today()
        client, gest, vendeur = comptes["client"], comptes["gestionnaire"], comptes["vendeur"]
        for i, (statut, decalage, esp, payer) in enumerate([
            ("validee", -6, 2, True), ("validee", 2, 0, False), ("en_attente", 5, 1, False),
            ("terminee", -20, 3, True), ("annulee", -3, 4, False), ("en_attente", 9, 6, False),
        ]):
            e = espaces[esp]
            debut = aujourdhui + timedelta(days=decalage)
            r = Reservation(id_client=client.id_utilisateur, id_gestionnaire=gest.id_utilisateur if statut != "en_attente" else None,
                            date_debut=debut, date_fin=debut + timedelta(days=1), type_location="journee", statut=statut,
                            heure_debut=time(9, 0), heure_fin=time(18, 0),
                            montant_ht=float(e.prix_jour) * 2, montant_tva=round(float(e.prix_jour) * 2 * 0.18),
                            montant_total=float(e.prix_jour) * 2 + round(float(e.prix_jour) * 2 * 0.18), espaces=[e])
            s.add(r)
            s.flush()
            if payer:
                s.add(Paiement(id_reservation=r.id_reservation, montant=float(r.montant_total), mode_paiement="wave", type_paiement="total"))
                pts = int(float(r.montant_total) // 1000)
                client.points_fidelite += pts
                s.add(PointHistorique(id_client=client.id_utilisateur, id_reservation=r.id_reservation, points=pts, motif=f"Réservation #{r.id_reservation} soldée"))
            elif statut == "validee":
                s.add(Paiement(id_reservation=r.id_reservation, montant=round(float(r.montant_total) * 0.6, 2), mode_paiement="orange_money", type_paiement="acompte"))

        for statut, lignes in [("servie", [(0, 2), (6, 1)]), ("prete", [(5, 1), (2, 1)]), ("en_preparation", [(4, 2), (1, 2)])]:
            total = sum(float(produits[i].prix) * q for i, q in lignes)
            c = Commande(id_vendeur=vendeur.id_utilisateur, statut=statut, montant_total=total, mode_paiement="especes", client_nom="Client de passage")
            for i, q in lignes:
                c.lignes.append(CommandeProduit(id_produit=produits[i].id_produit, quantite=q, prix_unitaire=produits[i].prix))
            s.add(c)
        s.commit()
        print("✅ Données de démonstration créées (mot de passe : demo1234)")


if __name__ == "__main__":
    main()
