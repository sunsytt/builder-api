"""Genera el blog: escribe artículos y datos en la plantilla de Astro y ejecuta `astro build`."""
import json
import os
import shutil
import subprocess
from pathlib import Path

from app.config import Settings
from app.exceptions import BuildError
from app.schemas import FONT_STACKS, AboutIn, BuildPayload, ContactIn, PostIn, ProjectIn, TemplateIn, LandingIn

_TEMPLATE_IGNORE = shutil.ignore_patterns("node_modules", "dist", ".astro")


def _quote(value: str) -> str:
    """Un string JSON también es un string YAML válido entre comillas dobles."""
    return json.dumps(value, ensure_ascii=False)


def post_to_markdown(post: PostIn, template: str | None = None) -> str:
    """Convierte un artículo del CMS al formato exacto que valida el schema del blog."""
    lines = [
        "---",
        f"title: {_quote(post.title)}",
        f"description: {_quote(post.description)}",
        f"pubDate: {post.pub_date.isoformat()}",
    ]
    if post.updated_date:
        lines.append(f"updatedDate: {post.updated_date.isoformat()}")
    lines += [
        f"category: {_quote(post.category)}",
        f"tags: [{', '.join(_quote(tag) for tag in post.tags)}]",
        f"draft: {'true' if post.draft else 'false'}",
        *([f"template: {_quote(template)}"] if template else []),
        "---",
        "",
        post.body_markdown.rstrip("\n"),
        "",
    ]
    return "\n".join(lines)


def projects_to_json(projects: list[ProjectIn]) -> list[dict]:
    """Mismos nombres que las props de ProjectCard.astro."""
    ordered = sorted(projects, key=lambda p: p.position)
    return [
        {
            "title": p.title,
            "description": p.description,
            "image": p.image_url or "",
            "technologies": p.technologies,
            "role": p.role,
            "learnings": p.learnings,
            "repoUrl": p.repo_url,
            "featured": p.featured,
        }
        for p in ordered
    ]


def about_to_json(about: AboutIn | None) -> dict | None:
    """Mismos nombres que las variables de sobre-mi.astro. None = el CMS aún no tiene la página."""
    if about is None:
        return None
    return {
        "title": about.title,
        "metaDescription": about.meta_description,
        "introParagraphs": about.intro_paragraphs,
        "timelineTitle": about.timeline_title,
        "timeline": [
            {"date": e.date_label, "title": e.title, "description": e.description} for e in about.timeline
        ],
        "learningTitle": about.learning_title,
        "learningNow": about.learning_now,
    }


def contact_to_json(contact: ContactIn | None) -> dict | None:
    """Mismos nombres que las variables de contacto.astro. None = el CMS aún no tiene la página."""
    if contact is None:
        return None
    return {
        "title": contact.title,
        "metaDescription": contact.meta_description,
        "intro": contact.intro,
        "linksIntro": contact.links_intro,
        "links": [{"label": link.label, "url": link.url} for link in contact.links],
    }

def skills_to_json(landing: LandingIn | None, about: AboutIn | None) -> dict:
    groups = [g for g in (landing.tech_groups if landing else []) if not g.is_learning_now]
    learning = next((g for g in (landing.tech_groups if landing else []) if g.is_learning_now), None)
    return {
        "groups": [{"title": g.name, "items": g.items} for g in groups if g.items],
        "learningNow": (about.learning_now if about and about.learning_now else (learning.items if learning else [])),
    }

def template_style(template: TemplateIn) -> str:
    """Variables CSS de una plantilla (se aplican en línea al <article>). Todo viene validado."""
    t, b = template.tokens, template.blocks
    variables = {
        "bg": t.background, "surface": t.surface, "text": t.text, "muted": t.muted,
        "accent": t.accent, "link": t.link, "border": t.border,
        "heading": FONT_STACKS[t.heading_font], "body": FONT_STACKS[t.body_font],
        "size": f"{t.base_size}px", "lh": f"{t.line_height:g}", "width": f"{t.content_width}ch",
        "radius": f"{t.radius}px",
    }
    for key in ("nota", "consejo", "advertencia", "cita"):
        block = getattr(b, key)
        variables[f"{key}-bg"] = block.bg
        variables[f"{key}-border"] = block.border
    return ";".join(f"--a-{name}:{value}" for name, value in variables.items())


def templates_to_json(payload: BuildPayload, warnings: list[str]) -> dict:
    """Mismo formato que lee BlogLayout.astro: { default, items: { slug: { style } } }."""
    items = {t.slug: {"style": template_style(t)} for t in payload.templates}
    default = payload.blog.default_template
    if default and default not in items:
        warnings.append(f"La plantilla predeterminada '{default}' no llegó al Builder: se usó el diseño original.")
        default = None
    return {"default": default, "items": items}


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _run(command: list[str], cwd: Path, timeout: int, env: dict | None = None) -> None:
    npm = shutil.which(command[0])
    if npm is None:
        raise BuildError(f"No encuentro '{command[0]}'. Instala Node.js (versión 18.20 o superior) y reinicia la terminal.")
    try:
        result = subprocess.run(
            [npm, *command[1:]],
            cwd=cwd,
            env={**os.environ, **(env or {})},
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise BuildError(f"'{' '.join(command)}' tardó más de {timeout} segundos y se canceló.") from exc
    if result.returncode != 0:
        tail = "\n".join((result.stdout + "\n" + result.stderr).strip().splitlines()[-40:])
        raise BuildError(f"Falló '{' '.join(command)}' (código {result.returncode}).", log=tail)

def blog_template_name(design: str) -> str:
    return "blog-journal" if design == "journal" else "blog"

class BlogRenderer:
    def __init__(self, settings: Settings, design: str = "base"):
        self.settings = settings
        name = blog_template_name(design)
        self.template_dir = settings.templates_dir / name
        self.workdir = settings.workspace_dir / name

    def ensure_dependencies(self) -> bool:
        """Instala las dependencias de npm una sola vez. Devuelve True si tuvo que instalarlas."""
        self._sync_template()
        if (self.workdir / "node_modules" / "astro").is_dir():
            return False
        _run(["npm", "ci"], self.workdir, self.settings.npm_install_timeout)
        return True

    def _sync_template(self) -> None:
        self.workdir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(self.template_dir, self.workdir, dirs_exist_ok=True, ignore=_TEMPLATE_IGNORE)

    def build(self, payload: BuildPayload, dest: Path, warnings: list[str]) -> dict:
        self.ensure_dependencies()

        content_dir = self.workdir / "src" / "content" / "blog"
        for old in content_dir.glob("*.md"):
            old.unlink()
        templates = templates_to_json(payload, warnings)
        for post in payload.posts:
            template = post.template
            if template and template not in templates["items"]:
                warnings.append(f"El artículo '{post.slug}' pide la plantilla '{template}', que no llegó al Builder.")
                template = None
            if post.hero_image_url:
                warnings.append(
                    f"El artículo '{post.slug}' tiene hero_image_url, pero el blog solo acepta imágenes "
                    "locales en heroImage; se omitió ese campo."
                )
            (content_dir / f"{post.slug}.md").write_text(post_to_markdown(post, template), encoding="utf-8")

        data_dir = self.workdir / "src" / "data"
        _write_json(data_dir / "projects.json", projects_to_json(payload.projects))
        _write_json(data_dir / "templates.json", templates)
        _write_json(data_dir / "skills.json", skills_to_json(payload.landing, payload.about))
        _write_json(data_dir / "about.json", about_to_json(payload.about))
        metrics = (
            {"script": payload.blog.metrics_script_url, "blogId": payload.blog.id}
            if payload.blog.metrics_script_url
            else None
        )
        _write_json(data_dir / "site.json", {"metrics": metrics})
        _write_json(data_dir / "contact.json", contact_to_json(payload.contact))
        if payload.about is None:
            warnings.append("El blog no tiene página 'Sobre mí' en el CMS: se generó vacía.")
        if payload.contact is None:
            warnings.append("El blog no tiene página 'Contacto' en el CMS: se generó vacía.")

        env = {"ASTRO_TELEMETRY_DISABLED": "1"}
        site_url = payload.blog.site_url
        if site_url:
            env["SITE_URL"] = site_url
        else:
            warnings.append(
                "El blog no tiene site_url en el CMS: el sitemap y las etiquetas canonical usan la "
                "dirección que trae astro.config.mjs por defecto."
            )

        dist = self.workdir / "dist"
        shutil.rmtree(dist, ignore_errors=True)
        _run(["npm", "run", "astro", "--", "build"], self.workdir, self.settings.astro_build_timeout, env)
        if not (dist / "index.html").is_file():
            raise BuildError("Astro terminó sin errores pero no generó dist/index.html.")

        shutil.copytree(dist, dest)
        return {
            "pages": sum(1 for _ in dest.rglob("*.html")),
            "publishedPosts": sum(1 for p in payload.posts if not p.draft),
            "drafts": sum(1 for p in payload.posts if p.draft),
            "siteUrl": site_url,
        }
