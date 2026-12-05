# builder-api

Servicio que genera el sitio estático (blog y landing) a partir del contenido del CMS, usando Astro. Devuelve el resultado como `.zip` y/o lo publica en GitHub para servirlo con GitHub Pages.

## Stack

- Python + FastAPI (servicio HTTP)
- Astro (generación del sitio estático)
- Node.js / npm
- Docker

## Arquitectura

- Escucha en el puerto **8001**.
- Es **privado**: no se publica ningún puerto hacia internet. Solo `cms-api` lo llama, autenticándose con `BUILDER_API_KEY`.
- Los `.zip` generados se guardan en un volumen de Docker, así que no hace falta S3.

```
cms-api ──(BUILDER_API_KEY)──▶ builder-api ──▶ Astro build ──▶ volumen con los .zip
```

## Variables de entorno

| Variable | Descripción |
|---|---|
| `BUILDER_API_KEY` | Clave compartida con `cms-api`; debe ser idéntica en ambos |

## Desarrollo local

```bash
python -m venv .venv
source .venv/Scripts/activate      # Git Bash en Windows
pip install -r requirements.txt
npm install
uvicorn app.main:app --reload --port 8001
```

## Docker

El repo incluye `Dockerfile` y `.dockerignore`:

```bash
cd ~/app/deploy
docker compose up -d --build builder
docker compose logs --tail 100 builder
```

La compilación de Astro necesita memoria: **mínimo 2 GB de RAM** (t3.small) y conviene agregar swap. Con 1 GB suele fallar.

## Problemas frecuentes

- **La generación falla con "killed" o se corta:** falta memoria; agrega swap o usa t3.medium.
- **401 desde el CMS:** `BUILDER_API_KEY` distinta entre `cms-api` y `builder-api`.
- **Builds lentos la primera vez:** descarga dependencias de npm; las siguientes son más rápidas.
