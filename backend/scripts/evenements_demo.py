"""
Ajoute des événements de démonstration (à venir, en cours, terminé) et une demande sur mesure.
Lancer depuis backend/ :  python -m scripts.evenements_demo   (idempotent)
"""
from datetime import date, datetime, timedelta

from sqlalchemy import select

from app.base_de_donnees import FabriqueSession
from app.modeles.evenement import DemandeEvenement, Evenement
from app.modeles.utilisateur import Utilisateur


def main() -> None:
    with FabriqueSession() as s:
        if s.scalar(select(Evenement.id_evenement).limit(1)):
            print("Événements déjà présents.")
            return
        maintenant = datetime.now().replace(minute=0, second=0, microsecond=0)
        h = timedelta(hours=1)
        d = timedelta(days=1)
        s.add_all([
            Evenement(titre="Atelier d'impression sur tissu (batik)", type="atelier_creatif",
                      description="Initiez-vous à la teinture et à l'impression sur tissu avec une artiste dakaroise.",
                      date_debut=maintenant + 4 * d, date_fin=maintenant + 4 * d + 3 * h, lieu="Open space Teranga",
                      prix=5000, places_max=15,
                      modalites="Inscription obligatoire. Paiement sur place en Wave, Orange Money ou espèces. Matériel fourni."),
            Evenement(titre="Découverte de la réalité virtuelle", type="experience_vr",
                      description="Essayez des casques VR : voyage, jeu et création 3D. Ouvert à tous.",
                      date_debut=maintenant + 11 * d, date_fin=maintenant + 11 * d + 4 * h, lieu="Salle Gorée",
                      prix=0, places_max=30, modalites="Gratuit. Une pièce d'identité est demandée à l'entrée."),
            Evenement(titre="Matinée networking des entrepreneurs", type="networking",
                      description="Café, rencontres et pitchs de 3 minutes avec la communauté de Liberté Center.",
                      date_debut=maintenant - h, date_fin=maintenant + 2 * h, lieu="Café L'Envol", prix=0,
                      modalites="Entrée libre jusqu'à épuisement des places."),
            Evenement(titre="Soirée portes ouvertes", type="evenement_prive",
                      description="Visite des espaces et présentation des offres.",
                      date_debut=maintenant - 12 * d, date_fin=maintenant - 12 * d + 3 * h, lieu="Liberté Center",
                      prix=0),
        ])
        client = s.scalar(select(Utilisateur).where(Utilisateur.email == "client@demo.sn"))
        if client:
            s.add(DemandeEvenement(
                id_client=client.id_utilisateur, titre="Anniversaire d'entreprise", type="evenement_prive",
                description="Soirée pour les 5 ans de notre agence, avec buffet et musique.",
                date_souhaitee=date.today() + timedelta(days=25), heure_debut=None, nb_invites=40,
                budget=400000, besoins="Sono, traiteur, décoration", telephone="771234567"))
        s.commit()
        print("Événements de démonstration ajoutés.")


if __name__ == "__main__":
    main()
