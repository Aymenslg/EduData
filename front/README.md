# Front — interface web

Le dossier `front/` contient l'interface HTML, CSS et JavaScript servie par FastAPI depuis la même origine que l'API.

- `index.html` fournit la structure de la page et la navigation.
- `assets/styles.css` définit le thème sombre et la mise en page responsive.
- `assets/app.js` appelle les routes `/api/...` pour l'assistant, les sources, les fichiers, les visualisations et l'état du système.
- `assets/edudata-circle-icon.png` fournit le favicon ; la version recadrée et transparente du logo s'affiche dans l'en-tête.

Le navigateur ne se connecte jamais directement aux bases de données. Pour lancer l'interface et l'API ensemble depuis la racine : `python -m uvicorn app:app --host 127.0.0.1 --port 8000 --reload`, puis ouvrir `http://127.0.0.1:8000`.
