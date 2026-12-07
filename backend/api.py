from pathlib import Path
import json
import re
import sqlite3
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import APP_NAME, UPLOAD_DIR, MAX_UPLOAD_MB
from backend.sources.source_registry import SourceRegistry
from backend.connectors.files.file_reader import inspect_file
from backend.orchestrator import Orchestrator
from backend.ingestion.tabular_processor import load_table
from backend.processing.statistical_analyzer import analyze_dataframe

app = FastAPI(title=APP_NAME, version="0.1.0")
FRONT_DIR = Path(__file__).resolve().parent.parent / "front"
registry = SourceRegistry()
orchestrator = Orchestrator(registry=registry)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/assets", StaticFiles(directory=FRONT_DIR / "assets"), name="assets")

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONT_DIR / "index.html")

class SourceIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    kind: str
    connection: str = Field(min_length=1)

class QueryIn(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    source_ids: list[str] = Field(default_factory=list)
    file_ids: list[str] = Field(default_factory=list)

@app.get("/health")
@app.get("/api/health")
def health():
    return {"status": "ok", "app": APP_NAME}

@app.get("/api/sources")
def list_sources():
    return registry.list_sources()

@app.post("/api/sources")
def add_source(payload: SourceIn):
    allowed = {"sqlite", "mongodb", "neo4j"}
    if payload.kind not in allowed:
        raise HTTPException(400, f"Type non supporté. Types autorisés: {sorted(allowed)}")
    return registry.add_source(payload.name, payload.kind, payload.connection)

@app.post("/api/sources/sqlite-upload")
async def upload_sqlite_source(name: str = Form(...), file: UploadFile = File(...)):
    """Store a user-selected SQLite database locally and register it read-only."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".sqlite", ".sqlite3", ".db"}:
        raise HTTPException(400, "Choisis un fichier SQLite (.sqlite, .sqlite3 ou .db).")
    clean_name = name.strip()
    if not clean_name or len(clean_name) > 100:
        raise HTTPException(422, "Le nom de la source doit contenir de 1 à 100 caractères.")
    content = await file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"Fichier trop volumineux (limite {MAX_UPLOAD_MB} Mo)")
    if not content.startswith(b"SQLite format 3\x00"):
        raise HTTPException(400, "Le fichier choisi n'est pas une base SQLite valide.")

    storage_dir = UPLOAD_DIR / "sqlite_sources"
    storage_dir.mkdir(parents=True, exist_ok=True)
    destination = storage_dir / f"{uuid4().hex}{suffix}"
    destination.write_bytes(content)
    try:
        # Check that SQLite can open the uploaded database before registering it.
        with sqlite3.connect(destination.resolve().as_uri() + "?mode=ro", uri=True) as db:
            check = db.execute("PRAGMA quick_check").fetchone()
            if not check or check[0] != "ok":
                raise sqlite3.DatabaseError("SQLite quick_check failed")
        return registry.add_source(clean_name, "sqlite", str(destination))
    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(400, "Impossible d'ouvrir cette base SQLite.") from exc

@app.delete("/api/sources/{source_id}")
def delete_source(source_id: str):
    if not registry.delete_source(source_id):
        raise HTTPException(404, "Source introuvable")
    return {"deleted": source_id}

@app.post("/api/sources/{source_id}/test")
def test_source(source_id: str):
    source = registry.get_source(source_id)
    if not source:
        raise HTTPException(404, "Source introuvable")
    return orchestrator.test_source(source)

@app.get("/api/sources/{source_id}/schema")
def source_schema(source_id: str):
    try:
        return orchestrator.discover_schema(source_id)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(502, "Impossible de lire le schéma de la source. Vérifie sa connexion.") from exc

@app.post("/api/files/upload")
async def upload_file(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".pdf", ".csv", ".xlsx", ".xls", ".json"}:
        raise HTTPException(400, "Formats acceptés : PDF, CSV, XLSX, XLS, JSON")
    content = await file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"Fichier trop volumineux (limite {MAX_UPLOAD_MB} Mo)")
    original_name = file.filename or f"fichier{suffix}"
    safe_name = re.sub(r"[^\w .-]+", "_", Path(original_name).name, flags=re.UNICODE).strip(" .")[:100]
    if not safe_name:
        safe_name = f"fichier{suffix}"
    if Path(safe_name).suffix.lower() != suffix:
        safe_name = f"{Path(safe_name).stem}{suffix}"
    # The storage key is generated by the server; the client filename is metadata only.
    stored_name = f"{uuid4().hex}{suffix}"
    destination = UPLOAD_DIR / stored_name
    destination.write_bytes(content)
    try:
        info = inspect_file(destination)
    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(400, f"Impossible de lire ce fichier : {exc}")
    destination.with_name(destination.name + ".meta.json").write_text(
        json.dumps({"filename": safe_name}, ensure_ascii=False), encoding="utf-8")
    return {"id": stored_name, "filename": safe_name, **info}

@app.get("/api/files")
def list_files():
    result = []
    for path in UPLOAD_DIR.iterdir():
        if path.is_file() and re.fullmatch(r"[0-9a-f]{32}(?:\.(?:pdf|csv|xlsx|xls|json)|_[\w .-]{1,100})", path.name):
            metadata_path = path.with_name(path.name + ".meta.json")
            if metadata_path.is_file():
                try:
                    filename = json.loads(metadata_path.read_text(encoding="utf-8")).get("filename", path.name)
                except Exception:
                    filename = "Fichier " + path.suffix.lstrip(".")
            else:
                filename = path.name[33:] if "_" in path.name[:33] else "Fichier " + path.suffix.lstrip(".")
            result.append({"id": path.name, "filename": filename,
                           "size_bytes": path.stat().st_size})
    return result

@app.get("/api/files/{file_id}/schema")
def file_schema(file_id: str):
    try:
        return next(iter(orchestrator.query_engine.discover([], [file_id]).values()))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

@app.post("/api/files/{file_id}/analyze")
def analyze_file(file_id: str):
    return _analyze_file(file_id)

def _analyze_file(file_id: str):
    # IDs are generated by upload_file. Never accept a path supplied by a client.
    if not re.fullmatch(r"[0-9a-f]{32}(?:\.(?:pdf|csv|xlsx|xls|json)|_[\w .-]{1,100})", file_id):
        raise HTTPException(400, "Identifiant de fichier invalide")
    root = UPLOAD_DIR.resolve()
    path = (root / file_id).resolve()
    if path.parent != root or not path.is_file():
        raise HTTPException(404, "Fichier introuvable")
    if path.suffix.lower() == ".pdf":
        raise HTTPException(415, "L'analyse statistique tabulaire ne prend pas en charge les PDF")
    try:
        return {"file_id": file_id, "analysis": analyze_dataframe(load_table(path))}
    except Exception as exc:
        raise HTTPException(400, f"Impossible d'analyser ce fichier : {exc}") from exc

@app.post("/api/query")
def ask(payload: QueryIn):
    return orchestrator.answer(payload.question, payload.source_ids, payload.file_ids)

@app.get("/api/models/status")
def model_status():
    return orchestrator.model_status()
