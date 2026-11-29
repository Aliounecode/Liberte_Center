# Guide du système de design « Envol » — `frontend/DESIGN.md`

Tout est dans `src/styles.css` (classes globales, thème `data-theme="jour|nuit"` via variables CSS). Ne pas créer de CSS de page sauf nécessité (layout spécifique) ; ne jamais coder de couleur en dur : utiliser les variables (`var(--...)`, voir `:root` dans styles.css).

## Classes
- Mise en page : `.page` `.page-entete` `.pile` `.rangee` `.grille` `.grille-2`
- Titres : `.titre-xl/.titre-l/.titre-m/.titre-s`, `.texte-doux`
- Surfaces : `.carte` `.carte-plate` `.carte-verre` `.carte-interactive`
- Boutons : `.btn` + `.btn-primaire|-secondaire|-fantome|-danger|-sombre` + `.btn-sm|-lg|-bloc|-icone`
- Formulaires : `.champ` `.saisie` `.rangee-champs` `.recherche` `.interrupteur` `.segments` `.puce`
- Feedback : `.badge[data-statut|data-role|data-ton]`, `.alerte(-succes|-info|-attente)`, `.etat-vide`, `.squelette`, `.progression`
- Stats : `.stat[data-ton]` > `.stat-icone .stat-valeur .stat-label`
- Tableaux : `.tableau-cadre > table.tableau` (`.num`, `.actions`)
- Modale : `.modale-fond > .modale(.modale-large) > .modale-entete / .modale-pied`
- Divers : `.visuel`, `.avatar`, `.entree`, `.chargeur`

## Composants (standalone, à importer dans `imports`)
`<app-icone nom taille>`, `<app-logo>`, `<app-image url alt largeur tailles>` (absolu, à placer dans un conteneur `position:relative`), `<app-motif graine>` (art de secours, à placer SOUS app-image), `<app-televerseur-image [urlActuelle] [graine] [enCours] libelle (fichierChoisi) (retire)>`, `<app-date-jour>`.
Services : `NotificationsService` (`succes/erreur/info`, `await confirmer({titre,message,confirmer,danger})` — remplace tout `confirm()`/`alert()`), `ThemeService` (`version()` pour re-rendre les graphiques), `core/utils/cloudinary.ts`.

## Règles
Français partout. Pas de `.component` dans les noms de fichiers. États de chargement = `.squelette`, vide = `.etat-vide` avec action, erreurs/succès = toasts. Garder la logique TS et les appels API existants. Graphiques Chart.js : couleurs lues depuis les variables CSS (`getComputedStyle`) et reconstruits quand `ThemeService.version()` change.
