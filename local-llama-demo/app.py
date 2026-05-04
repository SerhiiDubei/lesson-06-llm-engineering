"""
FastAPI proxy for Ollama — fixes CORS so browser can talk to localhost:11434.
Run: uvicorn app:app --reload --port 8000
"""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
import httpx
from pathlib import Path

app = FastAPI()

OLLAMA_URL = "http://localhost:11434"


@app.get("/", response_class=HTMLResponse)
async def root():
    return Path("index.html").read_text(encoding="utf-8")


@app.get("/api/tags")
async def get_tags():
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            r = await client.get(f"{OLLAMA_URL}/api/tags")
            return JSONResponse(r.json())
        except Exception as e:
            return JSONResponse({"error": str(e), "models": []}, status_code=503)


@app.post("/api/generate")
async def generate(request: Request):
    body = await request.json()
    body["stream"] = False
    async with httpx.AsyncClient(timeout=120) as client:
        try:
            r = await client.post(f"{OLLAMA_URL}/api/generate", json=body)
            return JSONResponse(r.json())
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=503)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
