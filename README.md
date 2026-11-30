# EduData Intelligence

Plateforme locale qui permet à un directeur de questionner des données éducatives en français, sans écrire SQL ou Cypher. Le moteur IA transforme la question en un plan JSON contrôlé ; le backend découvre les schémas, vérifie les sources, colonnes et filtres, exécute uniquement des opérations en lecture, relie les résultats sur des clés explicites, puis renvoie un tableau, une provenance et des données graphiques.

## Architecture

```text
app.py → front/ (interface Streamlit) → front/api_client.py → backend/api.py
                  │                                              │
                  └──────────────────────────────────────→ backend/orchestrator.py
                                                                  │
                                            ia/ (plan JSON/Ollama) ──┤
                                            backend/query_engine.py ─┘
                                                      │
                                  connecteurs SQLite / MongoDB / Neo4j / fichiers
```

Le modèle ne reçoit ni URI de connexion ni valeurs de données. Il propose un plan limité (objets, colonnes, filtres, jointures, agrégats). Le backend le valide et construit les lectures lui-même ; aucun SQL/Cypher libre produit par le modèle n'est exécuté. `front/` contient l'interface et son client API ; `backend/` contient les API, connecteurs et traitements ; `ia/` contient la planification et le client Ollama.

## Structure pédagogique

```text
app.py                 Point d'entrée Streamlit
front/                 Ce que l'utilisateur voit et manipule
ia/                    Compréhension de la question et génération du plan JSON
backend/               API, orchestration, validations, connecteurs et calculs
config.py              Configuration locale chargée depuis .env
data/                  Registre des sources et fichiers importés
docs/                  Architecture, sécurité et recette
tests/                 Tests automatisés
EduData_Intelligence_Datasets_Demo/ Jeux de démonstration synthétiques
```

Chaque dossier principal contient un README qui décrit ses fonctions et son parcours dans l'application.

## Sources et formats

- **SQLite** : sélection du fichier `.sqlite`, `.sqlite3` ou `.db` avec le bouton de parcours dans **Sources** ; la base est copiée dans le projet puis interrogée en lecture seule.
- **MongoDB** : découverte de collections et champs échantillonnés ; lectures `find` avec filtres validés.
- **Neo4j** : découverte de labels, propriétés et relations ; lecture de nœuds ou d'une relation directe entre deux labels, en session read-only.
- **CSV, Excel, JSON** : fichiers téléversés ; toutes les feuilles Excel peuvent être sélectionnées.
- Les résultats sont assemblés avec des clés de jointure que le plan doit nommer explicitement. Les indicateurs sont calculés avec pandas et les graphiques sont produits avec Plotly dans le front.

## Installation Windows / PowerShell

Prérequis : Python 3.12 et Ollama local avec le modèle `qwen2.5:1.5b`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
ollama pull qwen2.5:1.5b
```

Dans `.env`, configure si nécessaire `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `UPLOAD_DIR` et `MAX_UPLOAD_MB`. Garde le fichier `.env` privé.

## Démarrage

Terminal 1 — API :

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --reload
```

Terminal 2 — interface :

```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Ouvre `http://localhost:8501`. Swagger est à `http://127.0.0.1:8000/docs`. Ces commandes utilisent le runtime Python disponible sur le poste actuel, car le lanceur `.venv` pointe vers une installation Python absente. Sur un autre poste, crée un environnement virtuel avec Python 3.12 comme indiqué dans la section Installation.

## Premier test avec le jeu fourni

Le dossier `EduData_Intelligence_Datasets_Demo/` contient des données synthétiques cohérentes, sans données personnelles réelles.

1. Dans **Sources**, ajoute une source `sqlite`. Le chemin du fichier est :
   `EduData_Intelligence_Datasets_Demo\SQL\edudata_demo.sqlite` (utilise son chemin absolu).
2. Clique sur **Tester la connexion**, puis **Découvrir le schéma**.
3. Dans **Fichiers**, téléverse `CSV/synthese_etudiants.csv` ou `Excel/edudata_demo.xlsx`.
4. Dans **Assistant**, sélectionne la base et le fichier, puis demande par exemple :
   `Relie les étudiants de la base SQL au fichier synthese_etudiants.csv avec etudiant_id, puis calcule la moyenne de note_sur_20 par departement_id.`
5. Le résultat affiché inclut les lignes calculées, le plan validé, les sources et clés de jointure utilisées, ainsi que les avertissements éventuels. Choisis ensuite les axes et le type de graphique.

Pour MongoDB, l'URI doit préciser une base, par exemple `mongodb://127.0.0.1:27017/edudata_demo`. Pour Neo4j, ajoute une URI Bolt et un compte auquel le serveur accorde uniquement des permissions de lecture. Les instructions d'import des exemples sont dans `EduData_Intelligence_Datasets_Demo/NoSQL/MongoDB/` et `Graph/Neo4j/`.

## Fonctionnalités API

- `GET /api/health`, `GET /api/models/status`
- `GET /api/sources`, `POST /api/sources`, `DELETE /api/sources/{source_id}`
- `POST /api/sources/{source_id}/test`, `GET /api/sources/{source_id}/schema`
- `POST /api/files/upload`, `GET /api/files`, `GET /api/files/{file_id}/schema`
- `POST /api/files/{file_id}/analyze`
- `POST /api/query` avec `question`, `source_ids` et `file_ids`

## Limites connues

- L'accès SQL livré est SQLite ; PostgreSQL et MySQL ne sont pas encore implémentés.
- MongoDB utilise des lectures de documents et agrégations pandas ; aucun pipeline Mongo arbitraire n'est accepté. La découverte de champs repose sur un échantillon.
- Neo4j prend en charge les lectures de nœuds et un saut de relation ; les motifs multi-sauts ne sont pas générés.
- Chaque opération lit au plus 5 000 lignes, une jointure au plus 10 000 et une requête peut sélectionner cinq sources/fichiers. Les résultats tronqués sont accompagnés d'avertissements ; les agrégats sur une source tronquée ne représentent pas la totalité de cette source.
- Les PDF peuvent être importés mais ne participent pas encore aux questions de l'assistant.
- Les fichiers sont analysés via l'API/front tabulaire ; les graphiques de l'assistant sont disponibles quand le résultat contient des colonnes adaptées.
- Ollama doit être disponible pour planifier les questions. Sans lui, le système n'exécute rien et retourne `data_executed=false`.
- Les tests unitaires couvrent le moteur et le parcours SQLite + CSV. Les serveurs MongoDB/Neo4j et Ollama réels n'ont pas été utilisés dans les tests de cette livraison.

## Tests

```powershell
python -m pytest -v
Invoke-RestMethod http://127.0.0.1:8000/api/health
```
