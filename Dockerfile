FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

# Node.js 22 (el Builder compila Astro): se copia de la imagen oficial de Node.
COPY --from=node:22-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY templates ./templates
COPY scripts ./scripts

ENV WORKSPACE_DIR=/data/workspace ARTIFACTS_DIR=/data/artifacts
RUN useradd --create-home app && mkdir -p /data/workspace /data/artifacts && chown -R app:app /app /data
USER app

# Instala de una vez las dependencias de npm de los dos diseños (así la primera generación no tarda minutos).
# Si no hay red al construir, no falla: se instalarán en la primera generación.
RUN python -c "from app.config import get_settings; from app.services.blog_renderer import BlogRenderer; s=get_settings(); [BlogRenderer(s, d).ensure_dependencies() for d in ('base','journal')]" \
 || echo "npm se instalará en la primera generación"

EXPOSE 8001
VOLUME ["/data"]
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
