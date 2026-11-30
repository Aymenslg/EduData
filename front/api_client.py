import requests
from config import API_URL

def get(path):
    r = requests.get(f"{API_URL}{path}", timeout=15)
    r.raise_for_status()
    return r.json()

def post(path, **kwargs):
    # Local LLM planning can take longer than ordinary API actions on a CPU.
    timeout = 300 if path == "/api/query" else 60
    r = requests.post(f"{API_URL}{path}", timeout=timeout, **kwargs)
    r.raise_for_status()
    return r.json()

def delete(path):
    r = requests.delete(f"{API_URL}{path}", timeout=30)
    r.raise_for_status()
    return r.json()
