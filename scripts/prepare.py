"""Instala una sola vez las dependencias de npm del blog (para que la primera generación no tarde minutos).

Uso:  python scripts/prepare.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings  # noqa: E402
from app.exceptions import BuildError  # noqa: E402
from app.services.blog_renderer import BlogRenderer  # noqa: E402

try:
    installed = BlogRenderer(get_settings()).ensure_dependencies()
except BuildError as exc:
    sys.exit(f"ERROR: {exc.message}\n{exc.log}")

print("Dependencias instaladas." if installed else "Las dependencias ya estaban instaladas.")
