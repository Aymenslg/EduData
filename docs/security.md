# Sécurité et limites

- Le moteur IA ne reçoit pas les chaînes de connexion, chemins absolus ou valeurs des enregistrements. Il propose un plan JSON ; le backend contrôle le schéma et construit lui-même les opérations de lecture.
- Les fichiers sont présentés au planificateur avec des alias temporaires (`file1`, `file2`) et des objets (tables/feuilles), pas avec leur nom d'origine ni leur identifiant de stockage.
- SQLite est ouvert en `mode=ro` et `PRAGMA query_only=ON`; valeurs de filtres liées comme paramètres SQL. Utilise aussi un fichier/base de démonstration.
- MongoDB n'utilise que `find` et des filtres construits côté serveur. Configure un utilisateur MongoDB en lecture seule : la permission en base est la vraie barrière.
- Neo4j utilise une session `READ_ACCESS`, une liste limitée de motifs et un délai de transaction. Configure aussi un compte Neo4j qui ne peut pas écrire.
- Les identifiants de téléversement sont générés côté serveur et les chemins doivent rester dans `UPLOAD_DIR`. Taille maximale contrôlée par `MAX_UPLOAD_MB`.
- Cinq sources/fichiers maximum, 5 000 lignes par opération, 10 000 lignes par jointure et timeout côté Neo4j. Les limites et clés dupliquées sont signalées.
- Les URI de connexion enregistrées dans `data/metadata.db` sont actuellement stockées localement en clair. Protège le compte Windows et n'utilise que des identifiants dédiés read-only ; ne partage pas cette base.
- `.env`, la base locale et les fichiers téléversés ne doivent pas être partagés ou ajoutés à une archive.
- Utilise uniquement des données synthétiques ou anonymisées. Les PDF sont téléversables, mais ne sont pas encore interrogés dans l'assistant.

Les tests n'ont pas été exécutés avec de vrais serveurs MongoDB/Neo4j ni un modèle Ollama réel. Une revue de sécurité complète et des tests d'intégration sur serveurs restent nécessaires avant usage avec des données sensibles.
