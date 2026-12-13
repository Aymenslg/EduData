# Journal des modifications

## Nouvelle interface — 2026-12-13
- Refonte visuelle du front : fond noir, anneau décoratif, titres serif (Newsreader) avec accent lavande, navigation espacée et pastille d'état de l'API.
- Page Assistant recentrée sur un composeur unique : sélection des bases et fichiers par menus, suggestions de questions, ligne d'état des sources et résultats affichés en dessous.
- Le rafraîchissement automatique ne réinitialise plus la question en cours de saisie.
- Polices embarquées localement dans `front/assets/fonts/`.
- Nouveaux graphiques SVG : axes gradués, colonnes fines arrondies, ligne de moyenne, info-bulle au survol, choix de la mesure, de la dimension et du type (colonnes, barres, ligne). Les colonnes d'identifiants ne sont plus tracées dans les distributions.

## Architecture pédagogique - 2026-11-23
- Séparation des dossiers principaux : `front/` pour l'interface Streamlit, `ia/` pour la planification Ollama/JSON, `backend/` pour l'API et les traitements.
- Conservation de `app.py` comme point d'entrée simple afin de garder la commande Streamlit existante.
- Mise à jour des imports Python, des tests et de la documentation d'architecture ; ajout d'un README pédagogique dans chaque dossier principal.

## Orchestration multi-sources — 2026-11-18
- Ajout d'un planificateur Ollama JSON strict et d'un moteur qui découvre les schémas, valide les sources/colonnes/filtres, exécute les lectures SQLite, MongoDB, Neo4j et fichiers, puis effectue les jointures et agrégations explicites.
- Ajout d'opérations Neo4j à un saut relationnel, découverte de schéma, lignes de provenance, avertissements de cardinalité/limite et récapitulatif calculé depuis les données.
- Mise à jour du front Streamlit : sélection multiple de sources et fichiers, résultats réels, plan et provenance, analyse tabulaire et graphiques Plotly.
- Excel multi-feuilles proposé comme plusieurs objets interrogeables.
- Tests multi-tables SQL, SQLite + CSV, classeur Excel multi-feuilles, contrôles de sécurité, Mongo/Neo4j simulés et handlers API : 14 tests passants.
- Les appels aux services Ollama/MongoDB/Neo4j réels restent à valider.

## Version finale empaquetée — 2026-11-17
- Ajout de l'analyse descriptive tabulaire et des indicateurs éducatifs avec contrôle des plages.
- Ajout de `POST /api/files/{file_id}/analyze`, avec validation stricte des identifiants générés et refus des PDF.
- Modèle Ollama par défaut fixé à `qwen2.5:1.5b`.
- README complété avec lancement, vérifications et limites connues.

La première archive du 17 novembre ne contenait pas encore l'orchestration multi-sources ; cette mise à jour la développe mais conserve les limites listées dans le README.
