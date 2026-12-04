import json
import shutil
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.schemas import BuildPayload, PostIn, ProjectIn, TemplateIn
from app.services.blog_renderer import (
    about_to_json,
    contact_to_json,
    post_to_markdown,
    projects_to_json,
    template_style,
    templates_to_json,
)
from app.services.landing_renderer import LandingRenderer

client = TestClient(app)

POST = {
    "title": 'Título: con "comillas" y dos puntos',
    "slug": "titulo-raro",
    "description": "Descripción corta.",
    "body_markdown": "## Subtítulo\n\nTexto.",
    "category": "Frontend",
    "tags": ["astro", "blog"],
    "pub_date": "2026-09-21",
    "draft": False,
}
LANDING = {
    "site_title": "Katia · Desarrollo Frontend",
    "hero_title": "Interfaces <claras>",
    "about_paragraphs": ["Uno", "Dos"],
    "tech_groups": [
        {"name": "Web", "items": ["React"]},
        {"name": "Aprendiendo ahora", "is_learning_now": True, "items": ["Kotlin"]},
    ],
    "timeline_entries": [{"date_label": "2026", "title": "Algo", "description": "Desc"}],
    "links": [{"label": "Correo", "url": "mailto:a@b.com", "detail": "a@b.com"}],
}
ABOUT = {
    "meta_description": "Sobre Katia.",
    "intro_paragraphs": ["Primer párrafo.", "Segundo párrafo."],
    "timeline": [{"date_label": "2025–2026", "title": "Funlish", "description": "Frontend"}],
    "learning_now": ["Kotlin"],
}
CONTACT = {
    "meta_description": "Contacto de Katia.",
    "intro": "Escríbeme.",
    "links_intro": "O escríbeme por:",
    "links": [
        {"label": "GitHub", "url": "https://github.com/sunsytt"},
        {"label": "Email", "url": "mailto:a@b.com"},
    ],
}
BLOG = {"id": 1, "name": "Diary", "slug": "diary", "site_url": "https://ejemplo.com"}


def payload(**overrides) -> dict:
    return {
        "blog": BLOG, "posts": [POST], "projects": [], "landing": LANDING,
        "about": ABOUT, "contact": CONTACT, **overrides,
    }


def test_frontmatter_is_valid_yaml_and_matches_blog_schema():
    md = post_to_markdown(PostIn(**POST))
    head, body = md.split("---\n")[1], md.split("---\n", 2)[2]
    assert 'title: "Título: con \\"comillas\\" y dos puntos"' in head
    assert "pubDate: 2026-09-21" in head and 'tags: ["astro", "blog"]' in head
    assert "draft: false" in head and "updatedDate" not in head
    assert body.strip() == "## Subtítulo\n\nTexto."


def test_projects_json_uses_card_prop_names_and_order():
    projects = [
        ProjectIn(title="B", description="d", position=2, image_url=None),
        ProjectIn(title="A", description="d", position=1, image_url="/images/a.png", repo_url="https://x"),
    ]
    data = projects_to_json(projects)
    assert [p["title"] for p in data] == ["A", "B"]
    assert data[0]["image"] == "/images/a.png" and data[0]["repoUrl"] == "https://x"
    assert data[1]["image"] == ""


def test_about_and_contact_json_use_page_variable_names():
    about = about_to_json(BuildPayload(**payload()).about)
    assert about["introParagraphs"] == ["Primer párrafo.", "Segundo párrafo."]
    assert about["timeline"] == [{"date": "2025–2026", "title": "Funlish", "description": "Frontend"}]
    assert about["learningNow"] == ["Kotlin"] and about["timelineTitle"] == "Línea de tiempo"

    contact = contact_to_json(BuildPayload(**payload()).contact)
    assert contact["linksIntro"] == "O escríbeme por:" and contact["links"][1]["url"] == "mailto:a@b.com"

    assert about_to_json(None) is None and contact_to_json(None) is None


def test_landing_render_escapes_html_and_links_blog(tmp_path):
    dest = tmp_path / "landing"
    warnings: list[str] = []
    LandingRenderer(get_settings()).build(BuildPayload(**payload()), dest, warnings)
    html = (dest / "index.html").read_text(encoding="utf-8")
    assert "Interfaces &lt;claras&gt;" in html
    assert '<a href="https://ejemplo.com">Blog</a>' in html
    assert 'href="mailto:a@b.com"' in html and 'rel="noopener"' not in html.split("mailto:a@b.com")[1][:20]
    assert html.count('class="now"') == 1 and "<h2>Aprendiendo ahora</h2>" in html
    assert (dest / "css" / "base.css").is_file() and warnings == []


def test_landing_without_site_url_has_no_blog_link_and_warns(tmp_path):
    warnings: list[str] = []
    data = payload(blog={**BLOG, "site_url": None})
    LandingRenderer(get_settings()).build(BuildPayload(**data), tmp_path / "l", warnings)
    assert ">Blog</a>" not in (tmp_path / "l" / "index.html").read_text(encoding="utf-8")
    assert any("sin el enlace al blog" in w for w in warnings)


def test_rejects_unsafe_slug_and_long_description():
    assert client.post("/build", json=payload(posts=[{**POST, "slug": "../../etc"}])).status_code == 422
    assert client.post("/build", json=payload(posts=[{**POST, "description": "x" * 161}])).status_code == 422


def test_download_rejects_invalid_ids_and_names():
    assert client.get("/artifacts/..%2F..%2Fetc/blog.zip").status_code == 404
    assert client.get("/artifacts/20260101-000000-abcdef/otro.txt").status_code == 404
    assert client.get("/artifacts/20260101-000000-abcdef/blog.zip").status_code == 404


@pytest.mark.skipif(shutil.which("npm") is None, reason="Node.js/npm no está instalado")
def test_full_build_generates_blog_landing_and_zips():
    drafts = {**POST, "slug": "borrador", "draft": True}
    projects = [{"title": "Funlish", "description": "Proyecto", "featured": True, "technologies": ["React"]}]
    response = client.post("/build", json=payload(posts=[POST, drafts], projects=projects))
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["blog"]["publishedPosts"] == 1 and result["blog"]["drafts"] == 1
    assert result["landing"]["hasBlogLink"] is True and result["warnings"] == []

    out = get_settings().artifacts_dir / result["buildId"]
    assert (out / "blog" / "blog" / "titulo-raro" / "index.html").is_file()
    assert not (out / "blog" / "blog" / "borrador" / "index.html").exists()  # los borradores no se publican
    assert "Funlish" in (out / "blog" / "proyectos" / "index.html").read_text(encoding="utf-8")
    assert 'href="https://ejemplo.com/"' in (out / "blog" / "index.html").read_text(encoding="utf-8")
    about_html = (out / "blog" / "sobre-mi" / "index.html").read_text(encoding="utf-8")
    assert "Primer párrafo." in about_html and "Funlish" in about_html and "<h2" in about_html
    contact_html = (out / "blog" / "contacto" / "index.html").read_text(encoding="utf-8")
    assert 'href="https://github.com/sunsytt"' in contact_html and 'href="mailto:a@b.com"' in contact_html
    assert "Enviar mensaje" in contact_html  # el formulario visual sigue en la plantilla
    assert client.get(f"/artifacts/{result['buildId']}/blog.zip").status_code == 200
    assert client.get(f"/artifacts/{result['buildId']}/landing.zip").status_code == 200


@pytest.mark.skipif(shutil.which("npm") is None, reason="Node.js/npm no está instalado")
def test_build_without_about_and_contact_generates_empty_pages_and_warns():
    response = client.post("/build", json=payload(about=None, contact=None))
    assert response.status_code == 200, response.text
    result = response.json()
    assert any("Sobre mí" in w for w in result["warnings"]) and any("Contacto" in w for w in result["warnings"])
    out = get_settings().artifacts_dir / result["buildId"]
    assert "Esta página aún no tiene contenido." in (out / "blog" / "sobre-mi" / "index.html").read_text(encoding="utf-8")
    assert "Esta página aún no tiene contenido." in (out / "blog" / "contacto" / "index.html").read_text(encoding="utf-8")


def test_failed_astro_build_returns_500_with_log_and_leaves_no_partial_output(monkeypatch):
    from app.exceptions import BuildError
    from app.services import blog_renderer

    def fake_run(command, cwd, timeout, env=None):
        raise BuildError("Falló 'npm run astro -- build' (código 1).", log="[ERROR] error de prueba en el schema")

    monkeypatch.setattr(blog_renderer, "_run", fake_run)
    artifacts = get_settings().artifacts_dir
    before = {p.name for p in artifacts.glob("*")} if artifacts.exists() else set()

    response = client.post("/build", json=payload())

    assert response.status_code == 500
    assert "error de prueba en el schema" in response.json()["log"]
    assert "npm run astro" in response.json()["detail"]
    assert {p.name for p in artifacts.glob("*")} == before  # no quedan generaciones a medias


# ----------------------------------------------------------------- plantillas, bloques y tamaños
def _tpl(slug, **tokens):
    base = {
        "background": "#FFFFFF", "surface": "#F8FAFC", "text": "#0F172A", "muted": "#64748B",
        "accent": "#C9D58B", "link": "#5C6B2E", "border": "#E2E8F0",
        "heading_font": "Poppins", "body_font": "Inter",
        "base_size": 16, "line_height": 1.75, "content_width": 70, "radius": 8,
    }
    blocks = {
        "nota": {"bg": "#EFF6FF", "border": "#93C5FD"}, "consejo": {"bg": "#F0FDF4", "border": "#86EFAC"},
        "advertencia": {"bg": "#FFFBEB", "border": "#FCD34D"}, "cita": {"bg": "#F8FAFC", "border": "#C9D58B"},
    }
    return {"slug": slug, "tokens": {**base, **tokens}, "blocks": blocks}


DARK = _tpl("oscuro", background="#0F172A", text="#E2E8F0", heading_font="Lora", line_height=1.8)
BODY_WITH_BLOCKS = (
    '<aside class="bloque bloque-nota">\n\n**Nota:** texto con *cursiva*\n\n</aside>\n\n'
    'Un <span class="tam-g">texto grande</span> y **negrita**.'
)


def test_template_style_has_all_variables_and_resolved_fonts():
    style = template_style(TemplateIn(**DARK))
    assert style.startswith("--a-bg:#0F172A;")
    assert "--a-heading:'Lora', Georgia, serif" in style and "--a-body:'Inter', system-ui, sans-serif" in style
    assert "--a-size:16px" in style and "--a-lh:1.8" in style and "--a-width:70ch" in style
    assert "--a-nota-bg:#EFF6FF" in style and "--a-cita-border:#C9D58B" in style


def test_frontmatter_includes_template_only_when_given():
    assert 'template: "oscuro"' in post_to_markdown(PostIn(**POST), "oscuro")
    assert "template:" not in post_to_markdown(PostIn(**POST))


def test_unknown_default_or_post_template_warns_and_is_ignored():
    data = BuildPayload(**payload(blog={**BLOG, "default_template": "no-existe"}))
    warnings: list[str] = []
    assert templates_to_json(data, warnings) == {"default": None, "items": {}}
    assert any("no-existe" in w for w in warnings)


@pytest.mark.parametrize(
    "patch",
    [{"background": "red"}, {"background": "#000;}body{x:y"}, {"heading_font": "Evil'; }"}, {"base_size": 99}],
)
def test_rejects_unsafe_template_values(patch):
    bad = _tpl("x", **patch)
    assert client.post("/build", json=payload(templates=[bad])).status_code == 422


@pytest.mark.skipif(shutil.which("npm") is None, reason="Node.js/npm no está instalado")
def test_full_build_applies_post_and_default_templates_blocks_and_sizes():
    posts = [
        {**POST, "slug": "con-tema", "template": "oscuro", "body_markdown": BODY_WITH_BLOCKS},
        {**POST, "slug": "tema-del-sitio", "body_markdown": BODY_WITH_BLOCKS},
    ]
    data = payload(
        blog={**BLOG, "default_template": "clasico"}, posts=posts, templates=[DARK, _tpl("clasico")]
    )
    response = client.post("/build", json=data)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["warnings"] == []
    blog_dir = get_settings().artifacts_dir / result["buildId"] / "blog"

    own = (blog_dir / "blog" / "con-tema" / "index.html").read_text(encoding="utf-8")
    assert "themed" in own and "--a-bg:#0F172A" in own and "--a-heading:&#39;Lora&#39;" in own.replace("'", "&#39;")
    site_default = (blog_dir / "blog" / "tema-del-sitio" / "index.html").read_text(encoding="utf-8")
    default_tag = site_default.split("<article")[1].split(">")[0]
    assert "themed" in default_tag and "--a-bg:#FFFFFF" in default_tag and "Lora" not in default_tag  # el de Clásico, no el oscuro

    # bloques y tamaños llegan al HTML, con el Markdown de dentro ya convertido
    assert '<aside class="bloque bloque-nota">' in own
    assert "<strong>Nota:</strong>" in own and "<em>cursiva</em>" in own
    assert '<span class="tam-g">texto grande</span>' in own and "<strong>negrita</strong>" in own

    css = "".join(p.read_text(encoding="utf-8") for p in (blog_dir / "_astro").glob("*.css"))
    for rule in (".bloque-nota", ".bloque-advertencia", ".tam-xl", ".themed"):
        assert rule in css, rule


@pytest.mark.skipif(shutil.which("npm") is None, reason="Node.js/npm no está instalado")
def test_full_build_without_templates_keeps_original_article_markup():
    response = client.post("/build", json=payload(posts=[{**POST, "body_markdown": BODY_WITH_BLOCKS}]))
    assert response.status_code == 200, response.text
    blog_dir = get_settings().artifacts_dir / response.json()["buildId"] / "blog"
    html = (blog_dir / "blog" / "titulo-raro" / "index.html").read_text(encoding="utf-8")
    article_tag = html.split("<article")[1].split(">")[0]
    assert "themed" not in article_tag and "style=" not in article_tag  # diseño original intacto
    assert '<aside class="bloque bloque-nota">' in html  # los bloques funcionan igual sin plantilla

def test_api_key_is_required_when_configured(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "api_key", "secreta")
    assert client.post("/build", json={}).status_code == 401
    assert client.post("/build", json={}, headers={"X-API-Key": "mala"}).status_code == 401
    assert client.get("/artifacts/20240101-000000-abcdef/blog.zip").status_code == 401
    # con la clave correcta pasa la autenticación (y ya falla por otra cosa: 404 / 422)
    ok = {"X-API-Key": "secreta"}
    assert client.get("/artifacts/20240101-000000-abcdef/blog.zip", headers=ok).status_code == 404
    assert client.post("/build", json={}, headers=ok).status_code == 422
    assert client.get("/health").status_code == 200


def test_no_key_configured_allows_local_use():
    assert client.get("/artifacts/20240101-000000-abcdef/blog.zip").status_code == 404

def test_metrics_script_is_written_for_the_blog_and_validated():
    from app.schemas import BlogIn

    ok = BlogIn(id=3, name="B", slug="b", metrics_script_url="https://m.example.com/beacon.js")
    assert ok.metrics_script_url.endswith("/beacon.js")
    for bad in ['javascript:alert(1)', 'https://x.com/a"onload="x', "https://x.com/a b"]:
        with pytest.raises(Exception):
            BlogIn(id=3, name="B", slug="b", metrics_script_url=bad)
    assert BlogIn(id=3, name="B", slug="b").metrics_script_url is None


def test_landing_journal_renders_with_cms_data(tmp_path):
    dest = tmp_path / "landing"
    projects = [{"title": "Funlish", "description": "Plataforma", "technologies": ["React"]}]
    data = payload(blog={**BLOG, "design": "journal"}, projects=projects)
    warnings: list[str] = []
    LandingRenderer(get_settings(), "journal").build(BuildPayload(**data), dest, warnings)
    html = (dest / "index.html").read_text(encoding="utf-8")
    assert "Interfaces &lt;claras&gt;" in html and "Funlish" in html
    assert 'href="https://ejemplo.com"' in html and 'href="mailto:a@b.com"' in html
    assert (dest / "css").is_dir() and (dest / "js").is_dir() and (dest / "img").is_dir()
    assert warnings == []


def test_blog_design_rejects_unknown_value():
    with pytest.raises(Exception):
        BuildPayload(**payload(blog={**BLOG, "design": "otro"}))