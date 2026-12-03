import re
import hmac

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from app.config import get_settings
from app.exceptions import BuildError
from app.schemas import BuildPayload
from app.services.build_service import BuildService

def require_key(x_api_key: str = Header(default="")) -> None:
    """El Builder es interno: solo el CMS (que conoce la clave) puede usarlo. Sin CORS a propósito."""
    expected = get_settings().api_key
    if expected and not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Clave de API inválida")


app = FastAPI(title="API del Builder (generador)", version="0.2.0")


_BUILD_ID = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9a-f]{6}$")
_ARTIFACTS = {"blog.zip", "landing.zip"}


@app.post("/build", tags=["Generación"], dependencies=[Depends(require_key)])
def build(payload: BuildPayload, request: Request):
    """Recibe el contenido del CMS y genera el blog (Astro) y la landing (HTML)."""
    base_url = str(request.base_url).rstrip("/")
    return BuildService(get_settings()).run(payload, base_url)


@app.get("/artifacts/{build_id}/{name}", tags=["Generación"], dependencies=[Depends(require_key)])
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
