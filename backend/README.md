# Liberté Center — Backend (FastAPI + SQLAlchemy + Alembic)

## Installation (depuis `backend/`)

```bash
python -m venv venv
source venv/bin/activate          # Windows : venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # puis renseigner DATABASE_URL, SECRET_KEY, CLOUDINARY_*
```

## Base de données (Alembic)

**Nouvelle base vide :**
```bash
alembic upgrade head
python -m scripts.creer_admin admin@exemple.sn "MotDePasse123" Prénom Nom
```

**Base existante (créée avant la refonte, avec le SQL natif) :** ne rien recréer, indiquer à Alembic
que le schéma actuel correspond à la révision 0001, puis appliquer la suite :
```bash
alembic stamp 0001
alembic upgrade head              # applique 0002 : colonnes photo_public_id
alembic check                     # doit afficher "No new upgrade operations detected"
```
Si `alembic check` signale des écarts (types, index, contraintes) avec votre base réelle, faites
`alembic revision --autogenerate -m "alignement"` et relisez le fichier généré avant de l'appliquer.

**Modifier un modèle plus tard :**
```bash
alembic revision --autogenerate -m "description du changement"
alembic upgrade head
```

## Lancer l'API
```bash
uvicorn main:app --reload
```
Documentation interactive : http://localhost:8000/docs

## Images (Cloudinary)
- `POST /espaces/{id}/photo` et `POST /produits/{id}/photo` : champ multipart `fichier` (JPEG/PNG/WebP, 5 Mo max).
- `DELETE` sur les mêmes URLs : retire la photo (et la supprime de Cloudinary).
- L'image est optimisée par Cloudinary (`f_auto`, `q_auto`, 1600 px max) ; l'URL et le `public_id` sont stockés en base.

## Workflow de réservation et paiement
`en_attente` → (gestionnaire valide) `validee` → (client déclare un paiement Wave / Orange Money avec l'identifiant de transaction) paiement `en_verification` → (gestionnaire vérifie sur son relevé) `confirme` → acompte de 60 % du TTC atteint : réservation `confirmee`. Numéros du gérant : variables `NUMERO_WAVE`, `NUMERO_ORANGE_MONEY`. Voir `../DEPLOIEMENT.md` pour la mise en ligne.

## Tests
```bash
pip install -r requirements-dev.txt
pytest -q          # DATABASE_URL doit pointer vers une base de TEST migrée (alembic upgrade head)
```

## Structure
```
backend/
├── main.py
├── alembic.ini / alembic/        migrations
├── app/
│   ├── configuration.py          variables d'environnement
│   ├── base_de_donnees.py        moteur, session, Base
│   ├── modeles/                  modèles SQLAlchemy
│   ├── schemas/                  schémas Pydantic
│   ├── routes/                   routeurs FastAPI
│   ├── securite.py               bcrypt + JWT + rôles
│   ├── televersement.py          Cloudinary
│   └── fidelite.py / journalisation.py
├── scripts/creer_admin.py
└── tests/
```
