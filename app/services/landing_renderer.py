"""Genera la landing: rellena la plantilla HTML con los datos del CMS."""
import re
import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from app.config import Settings
from app.schemas import BuildPayload

# Logos incluidos en el diseño "journal" (img/tech/<nombre>.svg). Si una tecnología no tiene, se muestra su inicial.
KNOWN_LOGOS = {
    "astro", "github", "java", "jetpackcompose", "kotlin", "mvvm", "react",
    "retrofit", "seo", "stateflow", "tailwindcss", "uml",
}
PROJECT_COLORS = [("sage", False), ("blush", False), ("rose", True), ("night", True)]
PROJECT_PATTERNS = ["p-check", "p-dots", "p-stripe"]
LINK_ICONS = (("mailto:", "mail"), ("github", "github"), ("linkedin", "linkedin"))


def _logo_for(name: str) -> str | None:
    key = re.sub(r"[^a-z0-9]", "", name.lower())
    if key in KNOWN_LOGOS:
        return key
    if "github" in key:  # "Git y GitHub"
        return "github"
    return None


def _icon_for(label: str, url: str) -> str:
    text = f"{label} {url}".lower()
    if "correo" in text or "email" in text or "e-mail" in text:
        return "mail"
    for needle, icon in LINK_ICONS:
        if needle in text:
            return icon
    return "link"


def _brand(site_title: str, blog_name: str) -> str:
    """Nombre corto para el pie y el logo: lo que va antes de ' · ', ' | ' o ' — ' en el título."""
    head = re.split(r"\s+[·|—-]\s+", site_title, maxsplit=1)[0].strip()
    return head or blog_name


class LandingRenderer:
    def __init__(self, settings: Settings, design: str = "base"):
        self.design = design
        self.template_dir = settings.templates_dir / ("landing-journal" if design == "journal" else "landing")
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
        regular = [g for g in groups if not g["is_learning_now"]]
        learning = next((g for g in groups if g["is_learning_now"]), None)
        context = dict(
            landing=landing.model_dump(),
            blog_url=blog_url,
            tech_groups=regular,
            learning_group=learning,
        )
        if self.design == "journal":
            context.update(self._journal_context(payload, regular, learning))

        html = self.env.get_template("index.html.j2").render(**context)

        dest.mkdir(parents=True)
        (dest / "index.html").write_text(html, encoding="utf-8")
        for folder in ("css", "js", "img"):
            if (self.template_dir / folder).is_dir():
                shutil.copytree(self.template_dir / folder, dest / folder)
        return {"hasBlogLink": bool(blog_url), "blogUrl": blog_url}

    @staticmethod
    def _journal_context(payload: BuildPayload, regular: list[dict], learning: dict | None) -> dict:
        landing = payload.landing
        assert landing is not None
        brand = _brand(landing.site_title, payload.blog.name)

        tech_cards = [
            {"name": item, "group": g["name"], "logo": _logo_for(item)}
            for g in regular
            for item in g["items"]
        ][:8]
        tech_total = sum(len(g["items"]) for g in regular)

        # Proyectos: los del CMS; si no hay, las entradas de la línea de tiempo de la landing.
        projects = []
        source = sorted(payload.projects, key=lambda p: p.position)
        if source:
            for i, p in enumerate(source):
                color, light = PROJECT_COLORS[i % len(PROJECT_COLORS)]
                projects.append({
                    "title": p.title, "description": p.description, "technologies": p.technologies,
                    "color": color, "light_text": light, "pattern": PROJECT_PATTERNS[i % 3],
                    "label": (p.role[:24].rstrip() if p.role and len(p.role) <= 24 else p.title[:1].upper()),
                })
        else:
            for i, e in enumerate(landing.timeline_entries):
                color, light = PROJECT_COLORS[i % len(PROJECT_COLORS)]
                projects.append({
                    "title": e.title, "description": e.description, "technologies": [],
                    "color": color, "light_text": light, "pattern": PROJECT_PATTERNS[i % 3],
                    "label": e.date_label,
                })

        links = []
        for link in landing.links:
            links.append({**link.model_dump(), "icon": _icon_for(link.label, link.url)})

        email = next(
            (l.url[len("mailto:"):].split("?")[0] for l in landing.links if l.url.lower().startswith("mailto:")),
            None,
        )
        top = [brand] + [i for g in regular for i in g["items"]][:4]
        bottom = ([learning["name"]] + learning["items"][:5]) if learning and learning["items"] else []
        landing_dump = landing.model_dump()
        landing_dump["links"] = links
        return dict(
            landing=landing_dump, brand=brand, blog_name=payload.blog.name, email=email,
            tech_cards=tech_cards, tech_total=tech_total, projects=projects,
            marquee_top=top, marquee_bottom=bottom,
        )