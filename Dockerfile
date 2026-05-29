# ─── Stage 1: CSS build con Tailwind standalone CLI ─────────────────────────
FROM debian:12-slim AS css-builder

RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Scarica Tailwind CSS v3 standalone CLI — rileva architettura (amd64 o arm64)
# Usa v3 (non v4) perché input.css usa sintassi @tailwind base/components/utilities
ARG TAILWIND_VERSION=v3.4.17
RUN ARCH=$(uname -m) && \
    case "$ARCH" in \
      x86_64)  TAILWIND_ARCH="linux-x64" ;; \
      aarch64) TAILWIND_ARCH="linux-arm64" ;; \
      *) echo "Architettura non supportata: $ARCH" && exit 1 ;; \
    esac && \
    curl -sLo tailwindcss \
      "https://github.com/tailwindlabs/tailwindcss/releases/download/${TAILWIND_VERSION}/tailwindcss-${TAILWIND_ARCH}" && \
    chmod +x tailwindcss

# Copia solo quello che serve per il build CSS
COPY tailwind.config.js ./
COPY static/css/input.css ./static/css/
COPY app/web/templates/ ./app/web/templates/

# Compila CSS minificato
RUN ./tailwindcss -i static/css/input.css -o static/css/main.css --minify

# ─── Stage 2: Python deps + pre-download modello embedding ──────────────────
FROM python:3.11-slim AS py-builder

WORKDIR /build

# Dipendenze build C (per alcuni pacchetti come tokenizers)
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

# Copia pyproject.toml + codice (necessario per pip install non-editable)
COPY pyproject.toml ./
COPY app/ ./app/

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir . && \
    pip install --no-cache-dir setuptools

# Pre-scarica modello sentence-transformers a build-time
ARG EMBEDDING_MODEL=paraphrase-multilingual-mpnet-base-v2
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('${EMBEDDING_MODEL}')"

# ─── Stage 3: Runtime ────────────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

WORKDIR /app

# Copia pacchetti Python dal builder
COPY --from=py-builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=py-builder /usr/local/bin /usr/local/bin
# Copia modello embedding pre-scaricato
COPY --from=py-builder /root/.cache /root/.cache

# Copia CSS compilato
COPY --from=css-builder /build/static/css/main.css /app/static/css/main.css

# Copia codice applicativo
COPY app/ /app/app/
COPY static/js/ /app/static/js/
COPY static/img/ /app/static/img/
COPY pyproject.toml /app/

# Crea directory runtime (sovrascritte dai volumi in produzione)
RUN mkdir -p /app/pages /app/pages/.cache /app/data

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
