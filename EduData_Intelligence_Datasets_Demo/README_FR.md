# Jeu de données EduData Intelligence — démonstration synthétique

Tout le contenu est généré artificiellement avec une graine fixe. Il ne contient aucune donnée personnelle réelle.

## Volume et cohérence
- 1,000 étudiants fictifs ; 12 cours ; 4,509 inscriptions.
- 4,509 résultats ; 45,090 présences ; 13,527 devoirs ; 20,000 événements LMS.
- Identifiants de jointure cohérents : `etudiant_id`, `cours_id`, `inscription_id`.
- `note_sur_20` (0–20), `taux_presence_pct` (0–100), `devoirs_realises_pct` (0–100).

## Dossiers
- `CSV/` : tables relationnelles en CSV UTF-8 (BOM pour Excel) ; commence par `synthese_etudiants.csv` pour tester l'analyse du projet.
- `Excel/edudata_demo.xlsx` : classeur multi-feuilles de synthèse, étudiants, cours, inscriptions et résultats.
- `SQL/edudata_demo.sqlite` : base SQLite complète ; `requetes_demo.sql` contient des SELECT de vérification.
- `JSON/` : tableaux JSON utilisables pour tester l'import JSON du projet.
- `NoSQL/MongoDB/` : collections JSON et commande `mongoimport`.
- `Graph/Neo4j/` : CSV et script Cypher pour charger un graphe de démonstration.
- `PDF/` : syllabus synthétique de deux pages.
- `CSV/qualite_donnees_cas_limites.csv` : valeurs manquantes, doublons et valeurs hors plage intentionnels.

## Parcours de test de l'application
1. Démarre l'API et l'interface web selon le README du projet.
2. Dans l'interface web, ouvre **Fichiers**, importe `CSV/synthese_etudiants.csv`, puis lance l'analyse dans **Visualisation**.
3. Dans Swagger (`http://127.0.0.1:8000/docs`), utilise `POST /api/files/upload`, puis `POST /api/files/{file_id}/analyze` avec l'ID retourné.
4. Répète avec `Excel/edudata_demo.xlsx` et `JSON/synthese_etudiants.json`. Les feuilles Excel sont exposées comme objets distincts dans l'assistant.
5. Essaie `CSV/qualite_donnees_cas_limites.csv` pour observer les alertes de qualité.
6. Importe le PDF : il peut être inventorié/extrait, mais l'analyse statistique tabulaire doit répondre 415.
7. Pour SQLite, ajoute une source de type `sqlite` en parcourant `SQL/edudata_demo.sqlite`, puis teste la connexion et découvre le schéma.
8. MongoDB et Neo4j nécessitent leurs serveurs locaux et leurs outils d'import ; les scripts sont des exemples facultatifs.

## SQL et NoSQL
- SQLite : base prête à ouvrir, tables normalisées et clés étrangères.
- MongoDB : depuis le dossier `NoSQL/MongoDB`, après installation de MongoDB Database Tools, lance `./import_mongo.ps1`.
- Neo4j : copie les trois CSV dans le dossier `import` de Neo4j, puis exécute `:source import.cypher` dans Neo4j Browser (selon la configuration du serveur).

Les JSON sont acceptés par le lecteur de fichiers tabulaires du projet. L'assistant peut sélectionner jusqu'à cinq sources et fichiers et les relier lorsque le plan identifie des clés communes explicites. La visualisation affiche uniquement les résultats effectivement exécutés.
