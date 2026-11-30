import json
import shutil
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from ia.query_planner import QueryPlan, planner_prompt
from backend.query_engine import QueryEngine


class FakeRegistry:
    def __init__(self, source):
        self.source = source

    def get_source(self, source_id):
        return self.source if source_id == self.source["id"] else None


class FakeLLM:
    def __init__(self, plan):
        self.plan = plan
        self.prompt = ""

    def status(self):
        return {"available": True}

    def generate_json(self, prompt):
        self.prompt = prompt
        return json.dumps(self.plan)


def _create_sources(tmp_path):
    database = tmp_path / "school data.sqlite"
    with sqlite3.connect(database) as db:
        db.executescript("CREATE TABLE etudiants(etudiant_id TEXT, departement TEXT);"
                         "CREATE TABLE resultats(etudiant_id TEXT, note_sur_20 REAL);")
        db.executemany("INSERT INTO etudiants VALUES (?,?)", [("E1", "Info"), ("E2", "Info"), ("E3", "Data")])
        db.executemany("INSERT INTO resultats VALUES (?,?)", [("E1", 10), ("E2", 16), ("E3", 14)])
    return {"id": "sql-demo", "name": "SQLite Demo", "kind": "sqlite", "connection": str(database)}


def test_schema_grounded_multi_table_sql_join_and_aggregation(tmp_path):
    source = _create_sources(tmp_path)
    registry = FakeRegistry(source)
    engine = QueryEngine(registry, tmp_path / "uploads")
    inventory = engine.discover([source["id"]], [])
    plan = QueryPlan.model_validate({
        "operations": [
            {"operation_id": "students", "source_id": "sql-demo", "object_name": "etudiants",
             "columns": ["etudiant_id", "departement"], "limit": 100},
            {"operation_id": "grades", "source_id": "sql-demo", "object_name": "resultats",
             "columns": ["etudiant_id", "note_sur_20"], "limit": 100},
        ],
        "joins": [{"left": {"operation_id": "students", "column": "etudiant_id"},
                   "right": {"operation_id": "grades", "column": "etudiant_id"}, "how": "inner"}],
        "group_by": [{"operation_id": "students", "column": "departement"}],
        "metrics": [{"operation_id": "grades", "column": "note_sur_20", "function": "avg", "alias": "moyenne"}],
        "explanation": "Relier les notes aux étudiants et calculer la moyenne par département.",
    })
    result = engine.execute(plan, inventory)
    assert result["data_executed"] is True
    assert {row["moyenne"] for row in result["rows"]} == {13.0, 14.0}
    assert len(result["provenance"]) == 3
    assert result["read_only"] is True


def test_multi_source_join_across_sqlite_and_csv(tmp_path):
    source = _create_sources(tmp_path)
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    file_id = "a" * 32 + ".csv"
    pd.DataFrame({"etudiant_id": ["E1", "E2", "E3"], "note_sur_20": [10, 16, 14]}).to_csv(upload_dir / file_id, index=False)
    raw = {
        "operations": [
            {"operation_id": "students", "source_id": "sql-demo", "object_name": "etudiants",
             "columns": ["etudiant_id", "departement"], "limit": 100},
            {"operation_id": "grades", "source_id": "file1", "object_name": "table",
             "columns": ["etudiant_id", "note_sur_20"], "limit": 100},
        ],
        "joins": [{"left": {"operation_id": "students", "column": "etudiant_id"},
                   "right": {"operation_id": "grades", "column": "etudiant_id"}, "how": "inner"}],
        "group_by": [{"operation_id": "students", "column": "departement"}],
        "metrics": [{"operation_id": "grades", "column": "note_sur_20", "function": "avg", "alias": "moyenne"}],
        "explanation": "Relier les résultats CSV à la base SQLite et calculer la moyenne par département.",
    }
    from backend.orchestrator import Orchestrator
    llm = FakeLLM(raw)
    result = Orchestrator(registry=FakeRegistry(source), upload_dir=upload_dir, llm=llm).answer(
        "Moyenne des notes par département", ["sql-demo"], [file_id])
    assert result["data_executed"] is True
    assert sorted(row["moyenne"] for row in result["rows"]) == [13.0, 14.0]
    assert str(source["connection"]) not in llm.prompt


def test_empty_local_model_plan_falls_back_to_sqlite_department_average(tmp_path):
    source = _create_sources(tmp_path)
    llm = FakeLLM({"operations": [], "joins": [], "group_by": [], "metrics": [],
                   "explanation": "Aucune opération proposée."})
    result = __import__("backend.orchestrator", fromlist=["Orchestrator"]).Orchestrator(
        registry=FakeRegistry(source), upload_dir=tmp_path / "uploads", llm=llm
    ).answer("Calcule la moyenne des notes par département en reliant les tables avec etudiant_id.",
             [source["id"]], [])
    assert result["data_executed"] is True
    assert sorted(row["moyenne_note"] for row in result["rows"]) == [13.0, 14.0]


def test_empty_local_model_plan_falls_back_to_sqlite_and_csv_join(tmp_path):
    from backend.orchestrator import Orchestrator

    source = _create_sources(tmp_path)
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    file_id = "c" * 32 + ".csv"
    pd.DataFrame({"etudiant_id": ["E1", "E2", "E3"], "departement_id": ["Info", "Info", "Data"],
                  "note_sur_20": [10, 16, 14]}).to_csv(upload_dir / file_id, index=False)
    llm = FakeLLM({"operations": [], "joins": [], "group_by": [], "metrics": [],
                   "explanation": "Aucune opération proposée."})
    result = Orchestrator(registry=FakeRegistry(source), upload_dir=upload_dir, llm=llm).answer(
        "Relie la table etudiants de la base SQLite au fichier CSV avec etudiant_id et calcule la moyenne de note_sur_20 par département.",
        [source["id"]], [file_id])
    assert result["data_executed"] is True
    assert sorted(row["moyenne_note"] for row in result["rows"]) == [13.0, 14.0]
    assert len(result["provenance"]) == 3


def test_excel_workbook_sheets_are_available_as_query_objects(tmp_path):
    project = Path(__file__).resolve().parents[1]
    workbook = project / "EduData_Intelligence_Datasets_Demo" / "Excel" / "edudata_demo.xlsx"
    if not workbook.is_file():
        return
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    file_id = "b" * 32 + ".xlsx"
    shutil.copyfile(workbook, upload_dir / file_id)
    inventory = QueryEngine(FakeRegistry({}), upload_dir).discover([], [file_id])
    assert [obj["name"] for obj in inventory["file1"]["objects"]] == [
        "Synthese", "Etudiants", "Cours", "Inscriptions", "Resultats"]
    plan = QueryPlan.model_validate({"operations": [{"operation_id": "summary", "source_id": "file1",
        "object_name": "Synthese", "columns": ["cohorte", "note_sur_20"], "limit": 5000}],
        "group_by": [{"operation_id": "summary", "column": "cohorte"}],
        "metrics": [{"operation_id": "summary", "column": "note_sur_20", "function": "avg", "alias": "moyenne"}],
        "explanation": "Moyenne des notes par cohorte."})
    result = QueryEngine(FakeRegistry({}), upload_dir).execute(plan, inventory)
    assert result["data_executed"] is True and result["row_count"] == 4


def test_sql_filter_is_parameterized_and_select_only(tmp_path):
    source = _create_sources(tmp_path)
    engine = QueryEngine(FakeRegistry(source), tmp_path / "uploads")
    inventory = engine.discover([source["id"]], [])
    plan = QueryPlan.model_validate({
        "operations": [{"operation_id": "students", "source_id": "sql-demo", "object_name": "etudiants",
                        "columns": ["etudiant_id"], "filters": [{"column": "etudiant_id", "operator": "eq", "value": "E1' OR 1=1 --"}], "limit": 50}],
        "explanation": "Filtrer par identifiant.",
    })
    result = engine.execute(plan, inventory)
    assert result["rows"] == []
    contains = QueryPlan.model_validate({"operations": [{"operation_id": "students", "source_id": "sql-demo",
        "object_name": "etudiants", "columns": ["etudiant_id"], "filters": [
            {"column": "etudiant_id", "operator": "contains", "value": "E1"}], "limit": 50}],
        "explanation": "Rechercher un identifiant."})
    assert engine.execute(contains, inventory)["rows"][0]["SQLite Demo · etudiants · etudiant_id"] == "E1"
    with sqlite3.connect(source["connection"]) as db:
        assert db.execute("SELECT COUNT(*) FROM etudiants").fetchone()[0] == 3


def test_unselected_source_and_unknown_column_are_rejected(tmp_path):
    source = _create_sources(tmp_path)
    engine = QueryEngine(FakeRegistry(source), tmp_path / "uploads")
    inventory = engine.discover([source["id"]], [])
    outside = QueryPlan.model_validate({"operations": [{"operation_id": "op1", "source_id": "not-selected",
        "object_name": "etudiants", "columns": ["etudiant_id"]}], "explanation": "test"})
    try:
        engine.validate_plan(outside, inventory)
        assert False, "unselected source should be rejected"
    except ValueError as exc:
        assert "sélectionnée" in str(exc)
    bad_col = QueryPlan.model_validate({"operations": [{"operation_id": "op1", "source_id": "sql-demo",
        "object_name": "etudiants", "columns": ["password"]}], "explanation": "test"})
    try:
        engine.validate_plan(bad_col, inventory)
        assert False, "unknown column should be rejected"
    except ValueError as exc:
        assert "absente" in str(exc)


def test_schema_prompt_never_contains_connection_strings():
    schema = [{"source_id": "db1", "name": "private-source-name", "kind": "sqlite", "connection": "secret-db-path",
               "objects": [{"name": "students", "columns": [{"name": "id", "type": "TEXT"}]}]}]
    prompt = planner_prompt("Combien d'étudiants ?", schema)
    assert "secret-db-path" not in prompt
    assert "private-source-name" not in prompt
    assert '"students"' in prompt


def test_api_end_to_end_upload_and_query_sql_with_csv(tmp_path, monkeypatch):
    import asyncio
    import io
    from fastapi import UploadFile
    from backend import api

    database = tmp_path / "api-demo.sqlite"
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE departments(student_id TEXT, department TEXT)")
        db.executemany("INSERT INTO departments VALUES (?,?)", [("E1", "Info"), ("E2", "Info"), ("E3", "Data")])
    source = api.registry.add_source("SQLite API test", "sqlite", str(database))
    assert api.health()["status"] == "ok"
    upload = asyncio.run(api.upload_file(UploadFile(filename="notes.csv", file=io.BytesIO(
        b"student_id,note_sur_20\nE1,10\nE2,16\nE3,14\n"))))
    file_id = upload["id"]
    assert upload["filename"] == "notes.csv"
    assert "notes.csv" not in file_id
    assert any(item["filename"] == "notes.csv" for item in api.list_files())
    assert api._analyze_file(file_id)["analysis"]["rows"] == 3
    plan = {
        "operations": [
            {"operation_id": "students", "source_id": source["id"], "object_name": "departments",
             "columns": ["student_id", "department"], "limit": 100},
            {"operation_id": "grades", "source_id": "file1", "object_name": "table",
             "columns": ["student_id", "note_sur_20"], "limit": 100},
        ],
        "joins": [{"left": {"operation_id": "students", "column": "student_id"},
                   "right": {"operation_id": "grades", "column": "student_id"}, "how": "inner"}],
        "group_by": [{"operation_id": "students", "column": "department"}],
        "metrics": [{"operation_id": "grades", "column": "note_sur_20", "function": "avg", "alias": "moyenne"}],
        "explanation": "Moyenne des notes par département.",
    }
    llm = FakeLLM(plan)
    monkeypatch.setattr(api.orchestrator, "llm", llm)
    payload = api.ask(api.QueryIn(question="Moyenne des notes par département", source_ids=[source["id"]], file_ids=[file_id]))
    assert payload["data_executed"] is True
    assert payload["row_count"] == 2
    assert sorted(row["moyenne"] for row in payload["rows"]) == [13.0, 14.0]
    assert "notes.csv" not in llm.prompt


def test_sqlite_file_upload_registers_read_only_source(tmp_path, monkeypatch):
    import asyncio
    import io
    from fastapi import UploadFile
    from backend import api
    from backend.connectors.sql.sqlite_connector import SQLiteConnector
    from backend.sources.source_registry import SourceRegistry

    database = tmp_path / "database source.sqlite"
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE demo(id INTEGER)")
        db.execute("INSERT INTO demo VALUES (1)")
    upload_dir = tmp_path / "uploads"
    monkeypatch.setattr(api, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(api, "registry", SourceRegistry())
    result = asyncio.run(api.upload_sqlite_source(
        "Base de test", UploadFile(filename="demo.sqlite", file=io.BytesIO(database.read_bytes()))
    ))
    source = api.registry.get_source(result["id"])
    assert result["kind"] == "sqlite"
    assert Path(source["connection"]).is_file()
    assert SQLiteConnector(source["connection"]).query("SELECT * FROM demo")["rows"] == [{"id": 1}]
    with pytest.raises(ValueError, match="lecture|SELECT"):
        SQLiteConnector(source["connection"]).query("DELETE FROM demo")


def test_mongodb_query_uses_validated_filter_and_projection(tmp_path, monkeypatch):
    from backend.connectors.mongodb.mongo_connector import MongoConnector

    monkeypatch.setattr(MongoConnector, "database_name", lambda self: "demo")
    captured = {}
    def fake_find(self, database, collection, filter_doc, limit, projection):
        captured.update(database=database, collection=collection, filter=filter_doc, projection=projection)
        return [{"etudiant_id": "E1", "note_sur_20": 15}]
    monkeypatch.setattr(MongoConnector, "find", fake_find)
    inventory = {"mongo1": {"source_id": "mongo1", "name": "Mongo", "kind": "mongodb",
        "connection": "mongodb://localhost:27017/demo", "objects": [{"name": "resultats", "columns": [
            {"name": "etudiant_id", "type": "str"}, {"name": "note_sur_20", "type": "float"}]}]}}
    plan = QueryPlan.model_validate({"operations": [{"operation_id": "op1", "source_id": "mongo1", "object_name": "resultats",
        "columns": ["etudiant_id", "note_sur_20"], "filters": [{"column": "etudiant_id", "operator": "contains", "value": "E.*"}]}],
        "explanation": "Lire les résultats filtrés."})
    result = QueryEngine(FakeRegistry({"id": "mongo1", "name": "Mongo", "kind": "mongodb", "connection": "mongodb://localhost/demo"}), tmp_path).execute(plan, inventory)
    assert result["data_executed"] is True
    assert captured["filter"]["$and"][0]["etudiant_id"]["$regex"] == "E\\.\\*"
    assert captured["projection"] == {"etudiant_id": 1, "note_sur_20": 1}


def test_neo4j_relationship_plan_is_compiled_to_read_query(tmp_path, monkeypatch):
    from backend.connectors.neo4j.neo4j_connector import Neo4jConnector

    captured = {}
    def fake_read(self, query, parameters=None, limit=200):
        captured.update(query=query, parameters=parameters, limit=limit)
        return [{"source_etudiant_id": "E1", "target_nom_cours": "Python"}]
    monkeypatch.setattr(Neo4jConnector, "read", fake_read)
    inventory = {"neo1": {"source_id": "neo1", "name": "Neo4j", "kind": "neo4j", "connection": "bolt://user:secret@localhost:7687",
        "objects": [
            {"name": "Etudiant", "columns": [{"name": "etudiant_id", "type": "property"}]},
            {"name": "Cours", "columns": [{"name": "nom_cours", "type": "property"}]},
        ], "relationships": [{"from": "Etudiant", "type": "INSCRIT_A", "to": "Cours"}]}}
    plan = QueryPlan.model_validate({"operations": [{"operation_id": "op1", "source_id": "neo1", "object_name": "Etudiant",
        "target_label": "Cours", "relationship_type": "INSCRIT_A", "direction": "outgoing",
        "columns": ["source_etudiant_id", "target_nom_cours"], "filters": [{"column": "target_nom_cours", "operator": "eq", "value": "Python"}]}],
        "explanation": "Relier les étudiants aux cours."})
    result = QueryEngine(FakeRegistry({"id": "neo1", "name": "Neo4j", "kind": "neo4j", "connection": inventory["neo1"]["connection"]}), tmp_path).execute(plan, inventory)
    assert result["data_executed"] is True
    assert "MATCH (s:Etudiant)-[r:INSCRIT_A]->(t:Cours)" in captured["query"]
    assert "CREATE" not in captured["query"] and "CALL" not in captured["query"]
    assert captured["parameters"]["_filter_0"] == "Python"


def test_query_api_client_timeout_allows_local_model(monkeypatch):
    from front import api_client

    captured = {}
    class Response:
        def raise_for_status(self):
            pass
        def json(self):
            return {"ok": True}
    def fake_post(url, timeout, **kwargs):
        captured["url"] = url
        captured["timeout"] = timeout
        return Response()
    monkeypatch.setattr(api_client.requests, "post", fake_post)
    assert api_client.post("/api/query", json={"question": "test"}) == {"ok": True}
    assert captured["timeout"] == 300
