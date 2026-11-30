-- Requêtes SELECT de démonstration (compatible SQLite)
SELECT COUNT(*) AS nombre_etudiants FROM etudiants;
SELECT e.departement_id, ROUND(AVG(r.note_sur_20),2) AS moyenne FROM resultats r JOIN etudiants e USING(etudiant_id) GROUP BY e.departement_id ORDER BY moyenne DESC;
SELECT e.etudiant_id, c.nom_cours, r.note_sur_20, r.taux_presence_pct, r.devoirs_realises_pct
FROM resultats r JOIN etudiants e USING(etudiant_id) JOIN cours c USING(cours_id) ORDER BY e.etudiant_id LIMIT 25;
SELECT c.nom_cours, COUNT(*) AS inscrits, ROUND(AVG(r.note_sur_20),2) AS moyenne
FROM resultats r JOIN cours c USING(cours_id) GROUP BY c.cours_id ORDER BY inscrits DESC;
