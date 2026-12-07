# Tests et recette

## Installation locale

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -v
```

Smoke test API et interface : démarre les deux serveurs avec `npm run dev`, ouvre `http://127.0.0.1:5173` et exécute `Invoke-RestMethod http://127.0.0.1:8000/health`.

## Viewport checks

Check the interface at widths 1920px, 1280px, 768px and 390px. Confirm the header stays at the top, the title remains below it, cards fit the viewport without horizontal scrolling, and both add links remain visible.

## Parcours interface

1. Démarre Ollama et vérifie le modèle dans **État du système**.
2. Dans **Sources**, enregistre le chemin SQLite du jeu synthétique, teste la connexion puis découvre le schéma.
3. Dans **Fichiers**, charge `CSV/synthese_etudiants.csv` ou `Excel/edudata_demo.xlsx`, puis vérifie les statistiques.
4. Dans **Assistant**, sélectionne la base et le CSV, pose une question d'agrégation par département, contrôle le tableau, plan, provenance et graphique.
5. Vérifie aussi une question dont la jointure n'existe pas : le résultat doit être refusé/échouer sans prétendre qu'une donnée a été exécutée.
6. Pour MongoDB/Neo4j, importe les données via les exemples fournis, enregistre la source puis teste la connexion et la découverte de schéma.

## Vérification réalisée pour cette modification

- `14 passed` avec un Python 3.12 de vérification et les dépendances déjà présentes dans l'environnement du projet.
- Couverture : statistiques et fusion existantes, plan JSON, exclusion des chaînes de connexion/noms de fichiers du prompt, filtrage SQL paramétré (base SQLite dont le chemin contient des espaces), jointure multi-tables SQLite, jointure SQLite + CSV de bout en bout via les handlers API, lecture de toutes les feuilles Excel, opérateurs Mongo simulés et compilation d'une relation Neo4j simulée.
- Smoke test HTTP local : `/api/health` HTTP 200, upload CSV, analyse statistique et question SQLite + CSV avec moyenne par département ; résultat comparé au même calcul SQL indépendant sur la base de démonstration (5 départements concordants).
- La recette ci-dessus correspond à la version antérieure de l'interface Streamlit ; la nouvelle interface web est servie par FastAPI.
- Les appels MongoDB, Neo4j et Ollama n'ont pas été exécutés contre des serveurs réels. Le front n'a pas encore été lancé dans un navigateur au moment de cette recette.
- Le jeu réel du projet contient `data/metadata.db` et `.env` ; les tests ont utilisé des chemins temporaires définis par variables d'environnement pour ne pas modifier ces données.

Les agrégats sur des sources qui atteignent les limites 5 000/10 000 ne sont que partiels ; l'interface montre un avertissement. Pour valider une base complète plus large, il faudra ajouter de la pagination ou pousser les agrégats dans chaque moteur.
