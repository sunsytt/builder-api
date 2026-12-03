"""Orquesta una generación completa: blog + landing + zips + limpieza de generaciones viejas."""
import shutil
import threading
import time
import uuid
from datetime import datetime

from app.config import Settings
from app.schemas import BuildPayload
from app.services.blog_renderer import BlogRenderer
from app.services.landing_renderer import LandingRenderer

# El blog se construye siempre en la misma carpeta de trabajo (con su node_modules),
# así que solo puede haber una generación a la vez.
_BUILD_LOCK = threading.Lock()


class BuildService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.blog = BlogRenderer(settings)
        self.landing = LandingRenderer(settings)

    def run(self, payload: BuildPayload, base_url: str) -> dict:
        started = time.monotonic()
        build_id = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
        out = self.settings.artifacts_dir / build_id
        warnings: list[str] = []
        result: dict = {"status": "ok", "buildId": build_id}

        try:
            with _BUILD_LOCK:
                result["blog"] = self.blog.build(payload, out / "blog", warnings)
                self._zip(out, "blog")
                result["blog"]["zipUrl"] = f"{base_url}/artifacts/{build_id}/blog.zip"

            if payload.landing is None:
                warnings.append("El blog aún no tiene landing en el CMS: solo se generó el blog.")
                result["landing"] = None
            else:
                result["landing"] = self.landing.build(payload, out / "landing", warnings)
                self._zip(out, "landing")
                result["landing"]["zipUrl"] = f"{base_url}/artifacts/{build_id}/landing.zip"
        except Exception:
            shutil.rmtree(out, ignore_errors=True)  # no dejar generaciones a medias
            raise

        result["warnings"] = warnings
        result["durationSeconds"] = round(time.monotonic() - started, 1)
        self._cleanup()
        return result

    @staticmethod
    def _zip(out, name: str) -> None:
        shutil.make_archive(str(out / name), "zip", root_dir=out / name)

    def _cleanup(self) -> None:
        builds = sorted(p for p in self.settings.artifacts_dir.iterdir() if p.is_dir())
        for old in builds[: -self.settings.keep_last_builds]:
            shutil.rmtree(old, ignore_errors=True)
