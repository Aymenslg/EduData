# Schéma de démonstration

`departements (1) -> cours (N)` ; `etudiants (1) -> inscriptions (N) <- cours (1)` ; `inscriptions (1) -> resultats (1), presences (N), devoirs (N)`. `synthese_etudiants` agrège les résultats par étudiant. Dans MongoDB, chaque étudiant contient aussi un tableau `inscriptions`; les événements LMS sont une collection indépendante reliée par `etudiant_id`.
