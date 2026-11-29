"""
Crée (ou promeut) un compte administrateur.

Usage (depuis backend/, venv activé) :
    python -m scripts.creer_admin admin@exemple.sn "MotDePasse123" Prénom Nom
"""
import sys

from sqlalchemy import select

from app.base_de_donnees import FabriqueSession
from app.modeles.utilisateur import Utilisateur
from app.securite import hacher_mot_de_passe


def main() -> None:
    if len(sys.argv) != 5:
        print(__doc__)
        sys.exit(1)
    email, mot_de_passe, prenom, nom = sys.argv[1:5]

    with FabriqueSession() as session:
        utilisateur = session.scalar(select(Utilisateur).where(Utilisateur.email == email))
        if utilisateur is None:
            session.add(Utilisateur(
                nom=nom, prenom=prenom, email=email,
                mot_de_passe=hacher_mot_de_passe(mot_de_passe), role="admin",
            ))
            print(f"✅ Admin créé : {email}")
        else:
            utilisateur.role = "admin"
            utilisateur.actif = True
            print(f"✅ Compte existant promu admin : {email}")
        session.commit()


if __name__ == "__main__":
    main()
