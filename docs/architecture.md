# Architecture d'EduData Intelligence

## Dossiers

- `app.py` : point d'entrée ASGI pour FastAPI et Uvicorn.
- `front/` : interface HTML/CSS/JavaScript servie par Vite en développement (assistant, sources, fichiers, visualisations et système).
- `backend/api.py` : routes FastAPI, validation des entrées et contrats.
- `backend/orchestrator.py` : découvre le schéma, demande un plan, orchestre validation/exécution et renvoie un résultat sourcé.
- `ia/query_planner.py` et `ia/ollama_client.py` : modèle Pydantic du plan et génération JSON Ollama.
- `backend/query_engine.py` : introspection des sources, validation de chaque objet/colonne/filtre, exécution read-only, jointures, agrégations et provenance.
- `backend/connectors/` : adaptateurs SQLite, MongoDB et Neo4j.
- `backend/ingestion/` : lecteurs des fichiers importés.
- `backend/processing/` : analyse statistique, normalisation, fusion et provenance.
- `backend/visualization/` : recommandations de représentation des résultats.
- `tests/` : tests unitaires et parcours API simulé.

## Pourquoi trois dossiers principaux ?

- `front/` répond à : « Que voit et fait l'utilisateur ? »
- `ia/` répond à : « Comment une question devient-elle un plan de lecture ? »
- `backend/` répond à : « Comment les données sont-elles découvertes, validées, lues et calculées ? »

Vite sert l'interface sur `127.0.0.1:5173` et FastAPI les routes de données sur `127.0.0.1:8000`. En accès direct, FastAPI peut aussi servir l'interface et ses fichiers statiques sous `/assets/`.

## Parcours d'une question

1. L'utilisateur choisit explicitement les bases et fichiers autorisés.
2. Le backend découvre les tables, collections, labels, colonnes et relations. Les URI de connexion restent côté serveur.
3. Ollama reçoit la question et les schémas (pas les identifiants, chemins locaux ou lignes de données) et renvoie `QueryPlan` JSON.
4. Pydantic rejette les champs supplémentaires et valeurs hors limites. Le moteur vérifie que les sources ont été choisies, que les objets et colonnes existent, que les filtres sont dans la liste autorisée et que chaque jointure est explicite.
5. Les opérations sont compilées par le backend en `SELECT` paramétré, requête Mongo `find` ou motif Cypher de lecture construit depuis des identifiants de schéma validés. Les opérations d'écriture ne sont pas générées.
6. pandas relie les tables et calcule les indicateurs. Le résultat inclut le plan, les lignes, les avertissements et les détails de provenance.
7. `front/` affiche le tableau et génère une visualisation de comparaison à partir des lignes calculées.

`data_executed` n'est vrai que si les opérations de lecture ont produit au moins une ligne exploitable. Une absence d'Ollama, un schéma invalide ou un plan rejeté renvoie un état non exécuté.

## Capacités et plafonds

- SQLite, MongoDB, Neo4j et CSV, Excel, JSON.
- Excel : chaque feuille est exposée comme un objet sélectionnable.
- Maximum cinq sources/fichiers sélectionnés, cinq opérations dans un plan, 5 000 lignes lues par opération et 10 000 lignes finales.
- Les jointures avec clés vides sont traitées comme non correspondantes ; les clés répétées et les limites atteintes produisent des avertissements.
- Les statistiques de fichiers ont une route dédiée ; l'assistant PDF et les connecteurs MySQL/PostgreSQL restent hors du périmètre implémenté.
