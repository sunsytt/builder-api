"""Forma del JSON que manda el CMS en POST /build (los nombres son los de su API)."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
HEX_PATTERN = r"^#[0-9A-Fa-f]{6}$"

# Pilas CSS permitidas. Los valores de las plantillas terminan escritos en CSS, así que solo se
# aceptan nombres de esta lista y colores #RRGGBB: nada libre que pueda inyectar estilos.
FONT_STACKS = {
    "Poppins": "'Poppins', system-ui, sans-serif",
    "Inter": "'Inter', system-ui, sans-serif",
    "Lora": "'Lora', Georgia, serif",
    "Merriweather": "'Merriweather', Georgia, serif",
    "Playfair Display": "'Playfair Display', Georgia, serif",
    "Georgia": "Georgia, 'Times New Roman', serif",
    "Sistema": "system-ui, -apple-system, 'Segoe UI', sans-serif",
}
FontName = Literal["Poppins", "Inter", "Lora", "Merriweather", "Playfair Display", "Georgia", "Sistema"]
DESIGNS = ("base", "journal")
Design = Literal["base", "journal"]

class BlogIn(BaseModel):
    id: int
    name: str
    slug: str
    description: str = ""
    site_url: str | None = None
    default_template: str | None = Field(default=None, pattern=SLUG_PATTERN)
    design: Design = "base"  # diseño del blog y de la landing
    metrics_script_url: str | None = Field(default=None, pattern=r"^https?://[^\s\"'<>]+$")

class PostIn(BaseModel):
    title: str
    slug: str = Field(pattern=SLUG_PATTERN)  # se usa como nombre de archivo: nada de rutas
    description: str = Field(max_length=160)
    body_markdown: str = ""
    hero_image_url: str | None = None
    category: str
    tags: list[str] = Field(default_factory=list)
    pub_date: date
    updated_date: date | None = None
    draft: bool = False
    template: str | None = Field(default=None, pattern=SLUG_PATTERN)  # slug de la plantilla del artículo


class ProjectIn(BaseModel):
    title: str
    description: str
    image_url: str | None = None
    technologies: list[str] = Field(default_factory=list)
    role: str = ""
    learnings: str = ""
    repo_url: str | None = None
    featured: bool = False
    position: int = 0


class TechGroupIn(BaseModel):
    name: str
    is_learning_now: bool = False
    items: list[str] = Field(default_factory=list)


class TimelineEntryIn(BaseModel):
    date_label: str
    title: str
    description: str = ""


class LinkIn(BaseModel):
    label: str
    url: str
    detail: str | None = None


class LandingIn(BaseModel):
    site_title: str
    meta_description: str = ""
    hero_title: str
    hero_text: str = ""
    hero_primary_label: str = ""
    hero_secondary_label: str = ""
    about_title: str = "Sobre mí"
    about_paragraphs: list[str] = Field(default_factory=list)
    contact_title: str = "Contacto"
    contact_text: str = ""
    footer_text: str = ""
    tech_groups: list[TechGroupIn] = Field(default_factory=list)
    timeline_entries: list[TimelineEntryIn] = Field(default_factory=list)
    links: list[LinkIn] = Field(default_factory=list)


class AboutIn(BaseModel):
    meta_description: str = ""
    title: str = "Sobre mí"
    intro_paragraphs: list[str] = Field(default_factory=list)
    timeline_title: str = "Línea de tiempo"
    timeline: list[TimelineEntryIn] = Field(default_factory=list)
    learning_title: str = "Aprendiendo ahora"
    learning_now: list[str] = Field(default_factory=list)


class ContactLinkIn(BaseModel):
    label: str
    url: str


class ContactIn(BaseModel):
    meta_description: str = ""
    title: str = "Contacto"
    intro: str = ""
    links_intro: str = ""
    links: list[ContactLinkIn] = Field(default_factory=list)


class BlockStyleIn(BaseModel):
    bg: str = Field(pattern=HEX_PATTERN)
    border: str = Field(pattern=HEX_PATTERN)


class TemplateBlocksIn(BaseModel):
    nota: BlockStyleIn
    consejo: BlockStyleIn
    advertencia: BlockStyleIn
    cita: BlockStyleIn


class TemplateTokensIn(BaseModel):
    background: str = Field(pattern=HEX_PATTERN)
    surface: str = Field(pattern=HEX_PATTERN)
    text: str = Field(pattern=HEX_PATTERN)
    muted: str = Field(pattern=HEX_PATTERN)
    accent: str = Field(pattern=HEX_PATTERN)
    link: str = Field(pattern=HEX_PATTERN)
    border: str = Field(pattern=HEX_PATTERN)
    heading_font: FontName
    body_font: FontName
    base_size: int = Field(ge=14, le=22)
    line_height: float = Field(ge=1.3, le=2.2)
    content_width: int = Field(ge=50, le=90)
    radius: int = Field(ge=0, le=32)


class TemplateIn(BaseModel):
    slug: str = Field(pattern=SLUG_PATTERN)
    tokens: TemplateTokensIn
    blocks: TemplateBlocksIn


class BuildPayload(BaseModel):
    blog: BlogIn
    posts: list[PostIn] = Field(default_factory=list)
    templates: list[TemplateIn] = Field(default_factory=list)
    projects: list[ProjectIn] = Field(default_factory=list)
    landing: LandingIn | None = None
    about: AboutIn | None = None
    contact: ContactIn | None = None
