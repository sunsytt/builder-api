# API del Builder (generador)

Recibe el contenido del CMS y genera dos sitios estáticos: el **blog** (Astro) y la **landing** (HTML). Python + FastAPI, y Node.js para ejecutar `astro build`.

## Flujo

```
CMS ── POST /build (JSON) ──▶ Builder
                               ├─ blog:    escribe src/content/blog/*.md y src/data/{projects,about,contact}.json
                               │           en la plantilla de Astro y ejecuta `astro build`
                               ├─ landing: rellena templates/landing/index.html.j2 (Jinja2)
                               └─ empaqueta blog.zip y landing.zip
CMS ◀── JSON con el resultado y las URLs de descarga
```

"Subir" a Vercel **no** pasa por el Builder: la interfaz descarga los `.zip` y los publica.

## Puesta en marcha

Requisitos: Python 3.12 o 3.13 y **Node.js 18.20 o superior** (`node --version`).

```bash
python -m venv .venv && source .venv/Scripts/activate   # Git Bash en Windows; en Mac/Linux: .venv/bin/activate
pip install -r requirements.txt
python scripts/prepare.py        # instala las dependencias de npm del blog (solo una vez)
uvicorn app.main:app --port 8001 --reload
```

Documentación interactiva: http://localhost:8001/docs

## Conectarlo al CMS

En el `.env` del CMS:

```
USE_MOCKS=false
BUILDER_URL=http://localhost:8001
HTTP_TIMEOUT_SECONDS=300
```

y reinicia el CMS. Después, `POST /api/build` con `{"blogId": 1}` en el CMS genera los sitios de verdad.

**Importante:** el blog necesita `site_url` en el CMS (por ejemplo `PUT /api/blogs/1` con `{"site_url": "https://sunsytt.github.io"}`). Con ese valor el Builder arma el sitemap y las etiquetas canonical del blog y el enlace "Blog" de la landing. Sin él genera todo igual, pero avisa en `warnings`.

## Endpoints

| Método y ruta | Qué hace |
|---|---|
| `POST /build` | Genera blog y landing a partir del JSON del CMS |
| `GET /artifacts/{buildId}/blog.zip` · `.../landing.zip` | Descarga cada sitio generado |
| `GET /health` | Estado del servicio |

Respuesta de `POST /build`:

```json
{
  "status": "ok",
  "buildId": "20261119-042538-7df397",
  "blog": { "pages": 11, "publishedPosts": 6, "drafts": 0, "siteUrl": "https://sunsytt.github.io", "zipUrl": ".../blog.zip" },
  "landing": { "hasBlogLink": true, "blogUrl": "https://sunsytt.github.io", "zipUrl": ".../landing.zip" },
  "warnings": [],
  "durationSeconds": 3.6
}
```

Si falla `astro build`, responde `500` con `detail` y `log` (final de la salida de Astro). No se guarda ninguna generación a medias.

## Qué viene del CMS y qué está en la plantilla

| Sitio | Viene del CMS | Fijo en la plantilla |
|---|---|---|
| Blog | Artículos (los borradores no se publican), proyectos de **Inicio** y **Proyectos** (los de Inicio son los marcados `featured`), páginas **Sobre mí** y **Contacto**, URL del sitio | Hero, lista de tecnologías y llamada a la acción de Inicio; el formulario visual de Contacto; componentes, estilos y el SEO (autor, Open Graph) |
| Landing | Todos los textos de `landing`, grupos de tecnologías, línea de tiempo, enlaces y el enlace al blog | Logo, menú y títulos de sección |

Si el CMS aún no tiene la página **Sobre mí** o **Contacto**, el Builder genera esa página vacía ("Esta página aún no tiene contenido.") y lo avisa en `warnings`.

Las plantillas están en `templates/`. Para cambiar el diseño, edítalas ahí: el Builder las copia en cada generación.

## Pruebas

```bash
pytest
```

Incluye una generación real de Astro (necesita Node y red la primera vez para `npm ci`).

## Limitaciones conocidas

- Las imágenes de los proyectos son rutas a `templates/blog/public/images/`; el CMS guarda solo la URL, no sube archivos.
- `hero_image_url` de un artículo se omite (con aviso): el blog solo acepta imágenes locales en `heroImage`.
- Una sola generación a la vez (comparten la carpeta de trabajo de Astro).
- Se conservan las últimas 20 generaciones (`KEEP_LAST_BUILDS`).
- Probado en Linux; en Windows no lo he podido probar.

## Plantillas, bloques y tamaños de letra

El CMS manda `templates` (colores, tipografías y medidas ya validados) y cada artículo trae `template` (slug); el blog trae
`default_template`. El Builder escribe `src/data/templates.json` con las variables CSS `--a-*` ya armadas y
`BlogLayout.astro` las pone en el `<article>` (clase `themed`). Sin plantilla, el artículo queda exactamente como el diseño original.

- Los estilos viven en `templates/blog/src/styles/global.css`: `.themed`, `.bloque-*` (Nota, Consejo, Advertencia, Cita) y `.tam-s/.tam-g/.tam-xl`.
- El panel (`cms-front`) replica esas reglas en `.apv` (`src/index.css`) para su vista previa: si cambias una, cambia la otra.
- Las tipografías permitidas están en `app/schemas.py` (`FONT_STACKS`) y en el CMS (`app/models/schemas.py`); deben coincidir.
- Un artículo programado para el futuro llega como `draft: true`, así que no se incluye hasta su hora.
