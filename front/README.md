# Front — interface web

Le dossier `front/` contient l'interface HTML, CSS et JavaScript, servie en développement par Vite (`npm run dev`) et appelant l'API FastAPI.

- `index.html` fournit la structure de la page, l'en-tête et la navigation.
- `assets/styles.css` définit le thème « nuit » (fond noir, accent lavande, titres serif) et la mise en page responsive.
- `assets/app.js` appelle les routes `/api/...` pour l'assistant, les sources, les fichiers, les visualisations et l'état du système.
- `assets/fonts/` contient les polices Inter et Newsreader (licence SIL OFL) : l'interface fonctionne hors ligne.
- `assets/edudata-mark.png` est le logo de l'en-tête ; `assets/edudata-circle-icon.png` sert de favicon.

Page Assistant : la question se saisit dans le composeur ; les pastilles « Base de données » et « Fichier CSV / XLSX » ouvrent un menu pour choisir les sources ; les suggestions « Essayez » remplissent la question ; `Ctrl+Entrée` lance l'analyse. Le résultat (tableau, graphique, plan, provenance) s'affiche sous le composeur.

Le navigateur ne se connecte jamais directement aux bases de données.
