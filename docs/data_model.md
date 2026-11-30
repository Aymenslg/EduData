# Modèle de données de démonstration proposé

Entités relationnelles :
- departments(department_id, department_name)
- professors(professor_id, department_id, display_name)
- courses(course_id, department_id, course_title, credits)
- students(student_id, cohort, department_id) — identifiants fictifs
- enrollments(enrollment_id, student_id, course_id, academic_year, final_grade)
- timetables(session_id, course_id, professor_id, room_code, start_at)

MongoDB :
- lms_events : student_id fictif, course_id, event_type, event_time, duration_seconds
- forum_posts : post_id, course_id, author_pseudonym, topic, created_at
- learning_resources : resource_id, course_id, resource_type, title

Neo4j :
- (Course)-[:PREREQUISITE_OF]->(Course)
- (Professor)-[:TEACHES]->(Course)
- (Course)-[:COVERS]->(Skill)
- (Student)-[:ENROLLED_IN]->(Course)

Documents :
- PDF : syllabus, règlements, descriptions de cours
- Excel/CSV : emplois du temps, objectifs pédagogiques, statistiques agrégées

Toutes les données de démonstration doivent être synthétiques ou correctement anonymisées.
