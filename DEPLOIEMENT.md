# Déploiement de Liberté Center

Architecture : **Vercel** (frontend Angular) → **Render** (API FastAPI) → **PostgreSQL** ; images sur **Cloudinary**.
Fichiers prêts : `render.yaml` (racine), `frontend/vercel.json`, `.github/workflows/ci.yml`.

## 0. Avant de commencer
- Les tests passent en local (`backend/` : `pytest -q` ; `frontend/` : `npx ng test --watch=false` puis `npx ng build`). Le CI GitHub le fait à chaque push.
- Aucun secret dans Git : `backend/.env` est ignoré, ne jamais le committer.

## 1. Cloudinary (images)
1. Créer un compte, copier **Cloud name**, **API Key**, **API Secret** (Dashboard).
2. Ces 3 valeurs vont dans les variables du backend (étape 3). Sans elles, l'envoi de photos renvoie 503, le reste fonctionne.

## 2. Base de données PostgreSQL
Au choix :
- **Render** (déclarée dans `render.yaml`) : simple, mais vérifie les limites du plan gratuit (durée de vie, stockage) avant la production.
- **Supabase / Neon** : copier l'URL de connexion ; l'URL `postgresql://…` est convertie automatiquement en `postgresql+psycopg://…`. Le pooler Supabase (port 6543) est compatible (requêtes non préparées côté serveur).

> Base existante (créée avant Alembic) : exécuter une seule fois `alembic stamp 0001` puis `alembic upgrade head` (voir `backend/README.md`).

## 3. Backend sur Render
1. Render → **New → Blueprint** → choisir le dépôt `Liberte_Center` (branche à déployer). Render lit `render.yaml`.
2. Renseigner les variables marquées « à saisir » :

| Variable | Valeur |
|---|---|
| `DATABASE_URL` | fournie par la base Render, ou URL Supabase/Neon |
| `SECRET_KEY` | générée automatiquement (sinon `python -c "import secrets; print(secrets.token_hex(32))"`) |
| `CORS_ORIGINS` | URL du frontend, sans slash final, ex. `https://liberte-center.vercel.app` (plusieurs : séparées par des virgules) |
| `CLOUDINARY_CLOUD_NAME` / `_API_KEY` / `_API_SECRET` | étape 1 |
| `NUMERO_WAVE` / `NUMERO_ORANGE_MONEY` | numéros du gérant affichés aux clients pour payer (ex. `771234567`) |
| `TITULAIRE_PAIEMENT` | nom affiché du bénéficiaire (défaut : Liberté Center) |
| `ENVIRONMENT` | `production` |

3. Au démarrage, la commande `alembic upgrade head && uvicorn …` applique les migrations (`0001` à `0005`).
4. Vérifier : `https://<service>.onrender.com/sante` doit répondre `{"statut":"ok", …}`.
5. Plan gratuit : le service **s'endort après inactivité** (premier appel lent, ~30 s). Plan payant pour l'éviter.

## 4. Premier compte administrateur
Le plan gratuit de Render n'a pas de terminal : lance le script **depuis ton poste**, avec l'URL de la base de production :

```bash
cd backend
source venv/bin/activate            # Windows : venv\Scripts\activate
DATABASE_URL="<url de production>" SECRET_KEY=x python -m scripts.creer_admin admin@exemple.sn "MotDePasseSolide" Prénom Nom
```
Ne **pas** lancer `scripts.donnees_demo` ni `scripts.evenements_demo` en production (comptes de démo en `demo1234`).

## 5. Frontend sur Vercel
1. Dans `frontend/src/environments/environment.ts`, mettre `apiUrl` = URL Render (sans slash final), puis committer.
2. Vercel → **Add New → Project** → importer le dépôt, **Root Directory : `frontend`**. `vercel.json` fournit build, dossier `dist/frontend/browser` et la réécriture SPA (les liens `/evenements/12`, `/app/...` fonctionnent au rechargement).
3. Récupérer l'URL Vercel et la mettre dans `CORS_ORIGINS` côté Render, puis redéployer le backend.

## 6. Domaine personnalisé (optionnel)
- Vercel → Domains (ex. `libertecenter.com`) et, pour l'API, Render → Custom Domains (ex. `api.libertecenter.com`). Mettre à jour `apiUrl` et `CORS_ORIGINS`.

## 7. Recette après déploiement
1. Landing visible sans connexion ; événements affichés ; page `/evenements/<id>` s'ouvre en direct.
2. Inscription d'un client → réservation (créneau, HT / TVA / TTC corrects).
3. Gestionnaire : **valide** la réservation → le client voit « Validée · paiement attendu » et le numéro Wave / Orange Money.
4. Le client **déclare** son paiement (identifiant de transaction) → il apparaît dans « À vérifier » du gestionnaire.
5. Le gestionnaire compare l'identifiant à son relevé Wave / Orange Money → **confirme** → réservation « Confirmée ».
6. Envoi d'une photo (espace, produit, événement) → l'image s'affiche via Cloudinary.

## 8. Exploitation
- **Sauvegardes** : activer les sauvegardes automatiques du fournisseur de base de données ; tester une restauration.
- **Mises à jour du schéma** : chaque nouvelle migration (`alembic revision --autogenerate -m "…"`) est appliquée automatiquement au prochain déploiement ; toujours la tester sur une copie.
- **Logs** : Render → Logs ; l'API journalise les actions sensibles (page « Journal d'activité » côté admin).
- **Rotation des secrets** : changer `SECRET_KEY` déconnecte tous les utilisateurs (jetons invalidés).
- **Paiement mobile** : tant que les API Wave / Orange Money ne sont pas branchées, la vérification reste manuelle (comparaison des identifiants de transaction). Une même référence ne peut pas être réutilisée pour un même moyen de paiement.
