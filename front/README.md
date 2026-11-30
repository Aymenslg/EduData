# Front - interface utilisateur

Le dossier `front/` contient ce que l'utilisateur voit dans le navigateur.

## Fichiers

- `home.py` construit les onglets Assistant, Sources, Fichiers et État du système.
- `api_client.py` envoie les requêtes HTTP à l'API du backend.
- `__init__.py` permet d'importer le front comme un module Python.
- `app.py`, à la racine du projet, démarre Streamlit et appelle `render_home()`.

## Parcours d'une action

1. L'utilisateur saisit une question ou choisit une source/fichier dans `home.py`.
2. `api_client.py` appelle une route `/api/...`.
3. Le backend répond avec les sources, lignes calculées, avertissements ou erreurs.
4. `home.py` affiche les résultats ; Plotly construit le graphique à partir des lignes renvoyées.

Le front ne se connecte pas directement aux bases de données et n'exécute pas les calculs analytiques.

## Démarrer

Depuis la racine du projet : `python -m streamlit run app.py`.
