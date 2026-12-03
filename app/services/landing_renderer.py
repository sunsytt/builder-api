"""Genera la landing: rellena la plantilla HTML con los datos del CMS."""
import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from app.config import Settings
from app.schemas import BuildPayload


class LandingRenderer:
    def __init__(self, settings: Settings):
        self.template_dir = settings.templates_dir / "landing"
        self.env = Environment(
            loader=FileSystemLoader(self.template_dir),
            autoescape=select_autoescape(["html", "j2"], default_for_string=True, default=True),
            undefined=StrictUndefined,  # una variable que falta rompe la generación en vez de quedar vacía
        )

    def build(self, payload: BuildPayload, dest: Path, warnings: list[str]) -> dict:
        landing = payload.landing
        assert landing is not None

        blog_url = payload.blog.site_url
        if not blog_url:
            warnings.append(
                "El blog no tiene site_url en el CMS: la landing se generó sin el enlace al blog."
            )

        groups = [group.model_dump() for group in landing.tech_groups]
        html = self.env.get_template("index.html.j2").render(
            landing=landing.model_dump(),
            blog_url=blog_url,
            tech_groups=[g for g in groups if not g["is_learning_now"]],
            learning_group=next((g for g in groups if g["is_learning_now"]), None),
        )

        dest.mkdir(parents=True)
        (dest / "index.html").write_text(html, encoding="utf-8")
        shutil.copytree(self.template_dir / "css", dest / "css")
        return {"hasBlogLink": bool(blog_url), "blogUrl": blog_url}
