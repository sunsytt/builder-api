import re

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.config import get_settings
from app.exceptions import BuildError
from app.schemas import BuildPayload
from app.services.build_service import BuildService

app = FastAPI(title="API del Builder (generador)", version="0.1.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_BUILD_ID = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9a-f]{6}$")
_ARTIFACTS = {"blog.zip", "landing.zip"}


@app.post("/build", tags=["Generación"])
def build(payload: BuildPayload, request: Request):
    """Recibe el contenido del CMS y genera el blog (Astro) y la landing (HTML)."""
    base_url = str(request.base_url).rstrip("/")
    return BuildService(get_settings()).run(payload, base_url)


@app.get("/artifacts/{build_id}/{name}", tags=["Generación"])
def download(build_id: str, name: str):
    """Descarga el sitio generado como .zip (blog.zip o landing.zip)."""
    if not _BUILD_ID.match(build_id) or name not in _ARTIFACTS:
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    path = get_settings().artifacts_dir / build_id / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    return FileResponse(path, media_type="application/zip", filename=f"{build_id}-{name}")


@app.exception_handler(BuildError)
async def build_error_handler(_: Request, exc: BuildError):
    return JSONResponse(status_code=500, content={"detail": exc.message, "log": exc.log})


@app.get("/health", tags=["Sistema"])
def health():
    return {"status": "ok"}
