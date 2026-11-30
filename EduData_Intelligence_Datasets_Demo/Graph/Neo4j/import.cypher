LOAD CSV WITH HEADERS FROM 'file:///noeuds_etudiants.csv' AS row
MERGE (e:Etudiant {etudiant_id: row.etudiant_id}) SET e.cohorte = toInteger(row.cohorte), e.departement_id = row.departement_id;

LOAD CSV WITH HEADERS FROM 'file:///noeuds_cours.csv' AS row
MERGE (c:Cours {cours_id: row.cours_id}) SET c.nom_cours = row.nom_cours, c.departement_id = row.departement_id;

LOAD CSV WITH HEADERS FROM 'file:///relations_inscriptions.csv' AS row
MATCH (e:Etudiant {etudiant_id: row.etudiant_id}) MATCH (c:Cours {cours_id: row.cours_id}) MERGE (e)-[:INSCRIT_A {inscription_id: row.inscription_id}]->(c);
