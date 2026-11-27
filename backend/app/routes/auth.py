"""
Routes d'authentification.
Inscription des clients, connexion (login), récupération du profil courant.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.base_de_donnees import obtenir_connexion
from app.securite import (
    hacher_mot_de_passe,
    verifier_mot_de_passe,
    creer_jeton_acces,
    utilisateur_courant,
)
from app.schemas.utilisateur import (
    InscriptionClient,
    Connexion,
    UtilisateurReponse,
    JetonReponse,
)

router = APIRouter(prefix="/auth", tags=["Authentification"])


@router.post("/inscription", response_model=JetonReponse, status_code=status.HTTP_201_CREATED)
def inscription(donnees: InscriptionClient, conn=Depends(obtenir_connexion)):
    """
    Inscription d'un nouveau client.
    Le rôle est forcément 'client' (les autres rôles sont créés par un admin).
    """
    with conn.cursor() as cur:
        # Vérifier que l'email n'est pas déjà utilisé
        cur.execute("SELECT id_utilisateur FROM utilisateurs WHERE email = %s", (donnees.email,))
        if cur.fetchone() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cet email est déjà utilisé",
            )

        # Créer le compte
        mot_de_passe_hache = hacher_mot_de_passe(donnees.mot_de_passe)
        cur.execute(
            """
            INSERT INTO utilisateurs (nom, prenom, email, mot_de_passe, telephone, role)
            VALUES (%s, %s, %s, %s, %s, 'client')
            RETURNING id_utilisateur, nom, prenom, email, telephone, role, actif, date_inscription
            """,
            (donnees.nom, donnees.prenom, donnees.email, mot_de_passe_hache, donnees.telephone),
        )
        nouvel_utilisateur = cur.fetchone()
        conn.commit()

    jeton = creer_jeton_acces(
        {"sub": str(nouvel_utilisateur["id_utilisateur"]), "role": nouvel_utilisateur["role"]}
    )
    return JetonReponse(access_token=jeton, utilisateur=UtilisateurReponse(**nouvel_utilisateur))


@router.post("/login", response_model=JetonReponse)
def login(identifiants: OAuth2PasswordRequestForm = Depends(), conn=Depends(obtenir_connexion)):
    """
    Connexion. Retourne un jeton JWT.
    Compatible OAuth2 : le champ 'username' correspond à l'email.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id_utilisateur, nom, prenom, email, mot_de_passe, telephone, role, actif, date_inscription
            FROM utilisateurs
            WHERE email = %s
            """,
            (identifiants.username,),
        )
        utilisateur = cur.fetchone()

    if utilisateur is None or not verifier_mot_de_passe(
        identifiants.password, utilisateur["mot_de_passe"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not utilisateur["actif"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte est désactivé",
        )

    # Mettre à jour la dernière connexion
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE utilisateurs SET derniere_connexion = CURRENT_TIMESTAMP WHERE id_utilisateur = %s",
            (utilisateur["id_utilisateur"],),
        )
        conn.commit()

    jeton = creer_jeton_acces(
        {"sub": str(utilisateur["id_utilisateur"]), "role": utilisateur["role"]}
    )
    return JetonReponse(access_token=jeton, utilisateur=UtilisateurReponse(**utilisateur))


@router.get("/moi", response_model=UtilisateurReponse)
def profil_courant(utilisateur: dict = Depends(utilisateur_courant)):
    """Retourne les informations de l'utilisateur connecté."""
    return UtilisateurReponse(**utilisateur)