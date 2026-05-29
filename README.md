# WikiAI

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![GitHub stars](https://img.shields.io/github/stars/IceWizard98/wiki-ai?style=social)](https://github.com/IceWizard98/wiki-ai)
[![GitHub issues](https://img.shields.io/github/issues/IceWizard98/wiki-ai)](https://github.com/IceWizard98/wiki-ai/issues)

Enciclopedia generativa in italiano. L'utente cerca un argomento: se l'articolo non esiste, viene generato automaticamente da un LLM, arricchito di wikilink interni, tag e backlink verso articoli esistenti. Tutto avviene in background; il browser esegue il polling e reindirizza quando l'articolo è pronto.

## Funzionalità

- **Generazione on-demand** — ogni topic sconosciuto avvia una pipeline LLM asincrona
- **Wikilink bidirezionali** — forward linker (LLM, normalizzato) + backward linker (regex su slug) collegano articoli tra loro
- **Ricerca con autocomplete** — dropdown sugli articoli esistenti, creazione inline per topic nuovi
- **Navigazione** — pagine tag (`/tag/<tag>`), indice A–Z (`/indice`), articolo casuale
- **Dark mode** — toggle persistente + rispetto `prefers-color-scheme`
- **Mobile-first** — TOC drawer, reading bar, FAB back-to-top
- **SEO/GEO** — `robots.txt`, `llms.txt`, Schema.org JSON-LD (Article + BreadcrumbList + WebSite), canonical URL, `og:image`, `<time datetime>`, sitemap XML con pagine statiche

## Stack

| Layer | Tecnologia |
|---|---|
| Web | FastAPI + Jinja2 |
| CSS | Tailwind CSS v3 (build standalone CLI) |
| Database | SQLite + sqlite-vec (embedding similarity) |
| Embedding | sentence-transformers (`paraphrase-multilingual-mpnet-base-v2`) |
| LLM | Anthropic Claude / OpenAI / Ollama (configurabile) |
| Container | Docker multi-stage (css-builder → py-builder → runtime) |

## Avvio rapido

### Con Docker Compose (stack completo con Ollama)

```bash
cp .env.example .env   # oppure crea .env manualmente
docker compose up -d
```

L'app è disponibile su `http://localhost:8000`. Ollama scarica il modello al primo avvio (vedi `docker/ollama-entrypoint.sh`).

### Con LLM cloud (Anthropic o OpenAI)

```bash
cp .env.example .env
# Imposta LLM_PROVIDER e la chiave API nel .env
docker compose up wiki-ai -d   # solo il servizio app, senza Ollama
```

### Sviluppo locale

```bash
pip install -e ".[dev]"
# Genera il CSS (richiede Tailwind CLI standalone in PATH)
tailwindcss -i static/css/input.css -o static/css/main.css --watch

uvicorn app.main:app --reload
```

## Configurazione `.env`

| Variabile | Default | Descrizione |
|---|---|---|
| `LLM_PROVIDER` | `anthropic` | `anthropic` \| `openai` \| `ollama` |
| `LLM_MODEL` | `claude-sonnet-4-6` | Modello principale (writer) |
| `LLM_MODEL_FAST` | _(uguale a LLM_MODEL)_ | Modello per step veloci (metadata, linker) |
| `ANTHROPIC_API_KEY` | — | Richiesto se `LLM_PROVIDER=anthropic` |
| `OPENAI_API_KEY` | — | Richiesto se `LLM_PROVIDER=openai` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Endpoint Ollama |
| `EMBEDDING_PROVIDER` | `local` | `local` (sentence-transformers) \| `openai` |
| `SITE_BASE_URL` | `http://localhost:8000` | URL pubblico del sito (usato in sitemap, canonical, og:image) |
| `SECTION_PARALLELISM` | `4` | Sezioni generate in parallelo |

## Architettura

Architettura esagonale (Ports & Adapters):

```
app/
├── domain/          # Article, Outline — oggetti puri senza dipendenze
├── ports/           # Interfacce: LLMClient, EmbeddingClient, ArticleRepository, …
├── adapters/        # Implementazioni: AnthropicClient, OllamaClient, SQLiteArticleRepo, …
├── services/        # ArticleService, BacklinkService, RenderService
├── pipeline/        # Orchestrator + step della pipeline LLM
│   └── steps/       # TitleSlug → Outline → SectionWriter → Metadata → ForwardLinker
└── web/             # FastAPI router, template Jinja2, static JS
```

### Pipeline di generazione

```
topic
  ↓ TitleSlugStep       — titolo canonico + slug
  ↓ OutlineStep         — struttura a sezioni (JSON)
  ↓ SectionWriterStep   — corpo in Markdown (parallelo)
  ↓ MetadataStep        — description + tags
  ↓ ForwardLinkerStep   — inserisce [[slug|anchor]] verso articoli esistenti
  → salva su disco (.md) + SQLite + sitemap
  ↓ BacklinkService     — aggiorna articoli esistenti con link verso il nuovo
```

I wikilink `[[slug|testo]]` vengono risolti a HTML al momento del rendering da `RenderService`.

## Test

```bash
pytest                         # tutti i test
pytest tests/test_render_service.py   # singolo file
pytest -k "test_backward"     # filtro per nome
```

## Note di produzione

- Volumi Docker: `./pages` (Markdown sorgente) e `./data` (SQLite + sitemap) devono essere persistenti.
- Primo avvio con Ollama richiede 2–5 minuti per il download del modello.
- Il modello embedding (~400 MB) viene pre-scaricato a build-time nell'immagine Docker.
- `SITE_BASE_URL` deve essere l'URL pubblico reale per canonical URL e sitemap corretti.
