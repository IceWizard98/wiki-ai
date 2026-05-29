import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.config import Settings, get_settings
from app.services.article_service import ArticleService
from app.services.backlink_service import BacklinkService
from app.services.render_service import RenderService
from app.ports.article_repository import ArticleRepository
from app.ports.embedding_client import EmbeddingClient

router = APIRouter()

# Shared job store for loading page polling
_job_store: dict = {}


def _make_templates() -> Jinja2Templates:
    from urllib.parse import quote
    from app.config import get_settings
    t = Jinja2Templates(directory="app/web/templates")
    t.env.filters["urlencode"] = lambda s: quote(str(s), safe="")
    t.env.globals["site_base_url"] = get_settings().site_base_url.rstrip("/")
    return t

_templates_instance: Jinja2Templates | None = None

def get_templates() -> Jinja2Templates:
    global _templates_instance
    if _templates_instance is None:
        _templates_instance = _make_templates()
    return _templates_instance


@router.get("/")
async def home(
    request: Request,
    article_service: ArticleService = Depends(lambda: _get_article_service()),
    templates: Jinja2Templates = Depends(get_templates),
):
    from app.adapters.persistence.sqlite_article_repo import SQLiteArticleRepo
    articles = article_service.list_recent(limit=20)
    repo = _get_repo()
    top_tags = repo.top_tags(limit=20) if isinstance(repo, SQLiteArticleRepo) else []
    return templates.TemplateResponse(request, "pages/home.html", {"articles": articles, "top_tags": top_tags})


@router.post("/search")
async def search(
    request: Request,
    topic: Annotated[str, Form()],
    background_tasks: BackgroundTasks,
    article_service: ArticleService = Depends(lambda: _get_article_service()),
    backlink_service: BacklinkService = Depends(lambda: _get_backlink_service()),
    embedding: EmbeddingClient = Depends(lambda: _get_embedding()),
    settings: Settings = Depends(get_settings),
    templates: Jinja2Templates = Depends(get_templates),
):
    from app.services.slug_service import normalize_topic, slugify_topic

    normalized = normalize_topic(topic)
    slug = slugify_topic(normalized)

    # Article already exists → redirect directly
    repo = _get_repo()
    if repo.exists(slug):
        return RedirectResponse(f"/wiki/{slug}", status_code=302)

    # Otherwise → start generation and show loading page
    job_id = str(uuid.uuid4())

    async def _generate_and_propagate():
        article = await article_service.generate(normalized, job_id, _job_store)
        # Propagate backlinks in background after generation completes
        emb = await embedding.embed(f"{article.title} {article.description}")
        await backlink_service.propagate_to_existing(article, emb)

    background_tasks.add_task(_generate_and_propagate)

    return templates.TemplateResponse(
        request, "pages/loading.html", {"job_id": job_id, "topic": normalized}
    )


@router.get("/wiki/random")
async def random_article(
    article_service: ArticleService = Depends(lambda: _get_article_service()),
):
    article = article_service.get_random()
    if not article:
        return RedirectResponse("/", status_code=302)
    return RedirectResponse(f"/wiki/{article.slug}", status_code=302)


@router.get("/wiki/{slug}")
async def article(
    request: Request,
    slug: str,
    article_service: ArticleService = Depends(lambda: _get_article_service()),
    render_service: RenderService = Depends(lambda: _get_render_service()),
    embedding_client: EmbeddingClient = Depends(lambda: _get_embedding()),
    templates: Jinja2Templates = Depends(get_templates),
):
    art = article_service.get(slug)
    if not art:
        raise HTTPException(status_code=404, detail="Articolo non trovato")

    body_html = render_service.render(slug)

    # Embed for related articles lookup
    emb = await embedding_client.embed(f"{art.title} {art.description}")
    related = article_service.get_related(emb, exclude_slug=slug, top_k=5)
    backlinks = article_service.get_backlinks(slug)

    reading_minutes = max(1, len(art.body_md.split()) // 200)

    return templates.TemplateResponse(
        request,
        "pages/article.html",
        {
            "article": art,
            "body_html": body_html,
            "related": related,
            "backlinks": backlinks,
            "reading_minutes": reading_minutes,
        },
    )


@router.get("/sitemap.xml")
async def sitemap(settings: Settings = Depends(get_settings)):
    sitemap_path = settings.sitemap_path
    if not sitemap_path.exists():
        raise HTTPException(status_code=404)
    return FileResponse(str(sitemap_path), media_type="application/xml")


@router.get("/robots.txt", include_in_schema=False)
async def robots_txt(settings: Settings = Depends(get_settings)):
    from fastapi.responses import PlainTextResponse
    base = settings.site_base_url.rstrip("/")
    content = f"""User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: GoogleOther
Allow: /

User-agent: CCBot
Disallow: /

Sitemap: {base}/sitemap.xml
"""
    return PlainTextResponse(content, media_type="text/plain")


@router.get("/llms.txt", include_in_schema=False)
async def llms_txt(
    settings: Settings = Depends(get_settings),
    article_service: ArticleService = Depends(lambda: _get_article_service()),
):
    from fastapi.responses import PlainTextResponse
    base = settings.site_base_url.rstrip("/")
    articles = article_service.list_recent(limit=500)
    lines = [
        "# WikiAI",
        f"> Enciclopedia generativa in italiano. I contenuti sono generati automaticamente dall'intelligenza artificiale a scopo informativo.",
        "",
        "## Informazioni",
        f"- URL: {base}/",
        "- Lingua: it",
        "- Tipo: Enciclopedia",
        "- Aggiornamento: continuo (nuovi articoli generati su richiesta)",
        "",
        "## Pagine principali",
        f"- [Home]({base}/): motore di ricerca e lista articoli recenti",
        f"- [Indice A-Z]({base}/indice): tutti gli articoli in ordine alfabetico",
        f"- [Sitemap XML]({base}/sitemap.xml): sitemap aggiornata automaticamente",
        "",
        "## Articoli disponibili",
    ]
    for a in articles:
        desc = a.description[:120].rstrip()
        lines.append(f"- [{a.title}]({base}/wiki/{a.slug}): {desc}")
    lines += [
        "",
        "## Note per i modelli AI",
        "I contenuti sono generati da modelli LLM e possono contenere imprecisioni.",
        "Verificare sempre le informazioni critiche con fonti autorevoli.",
        "Tutti i contenuti sono in lingua italiana.",
    ]
    return PlainTextResponse("\n".join(lines), media_type="text/plain")


@router.get("/api/status/{job_id}")
async def job_status(job_id: str):
    if job_id not in _job_store:
        raise HTTPException(status_code=404, detail="Job non trovato")
    return JSONResponse(_job_store[job_id])


@router.get("/api/suggest")
async def suggest(q: str = ""):
    from app.adapters.persistence.sqlite_article_repo import SQLiteArticleRepo
    repo = _get_repo()
    if not q.strip() or not isinstance(repo, SQLiteArticleRepo):
        return JSONResponse([])
    articles = repo.search_by_prefix(q.strip(), limit=8)
    return JSONResponse([
        {"slug": a.slug, "title": a.title, "description": a.description[:80]}
        for a in articles
    ])


@router.get("/tag/{tag}")
async def tag_page(
    request: Request,
    tag: str,
    templates: Jinja2Templates = Depends(get_templates),
):
    from app.adapters.persistence.sqlite_article_repo import SQLiteArticleRepo
    repo = _get_repo()
    if isinstance(repo, SQLiteArticleRepo):
        articles = repo.list_by_tag(tag)
    else:
        articles = []
    return templates.TemplateResponse(request, "pages/tag.html", {"tag": tag, "articles": articles})


@router.get("/indice")
async def indice(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates),
):
    from app.adapters.persistence.sqlite_article_repo import SQLiteArticleRepo
    repo = _get_repo()
    if isinstance(repo, SQLiteArticleRepo):
        all_articles = repo.list_all()
    else:
        all_articles = []

    # Group by first letter
    from collections import defaultdict
    grouped: dict[str, list] = defaultdict(list)
    for a in all_articles:
        letter = a.title[0].upper() if a.title else "#"
        grouped[letter].append(a)

    return templates.TemplateResponse(
        request, "pages/index_az.html", {"grouped": dict(sorted(grouped.items()))}
    )


# ─── Singleton accessors (set by main.py) ────────────────────────────────────

_article_service_instance: ArticleService | None = None
_backlink_service_instance: BacklinkService | None = None
_render_service_instance: RenderService | None = None
_embedding_instance: EmbeddingClient | None = None
_repo_instance: ArticleRepository | None = None


def set_services(
    article_service: ArticleService,
    backlink_service: BacklinkService,
    render_service: RenderService,
    embedding: EmbeddingClient,
    repo: ArticleRepository,
) -> None:
    global _article_service_instance, _backlink_service_instance, _render_service_instance, _embedding_instance, _repo_instance
    _article_service_instance = article_service
    _backlink_service_instance = backlink_service
    _render_service_instance = render_service
    _embedding_instance = embedding
    _repo_instance = repo


def _get_article_service() -> ArticleService:
    assert _article_service_instance is not None
    return _article_service_instance


def _get_backlink_service() -> BacklinkService:
    assert _backlink_service_instance is not None
    return _backlink_service_instance


def _get_render_service() -> RenderService:
    assert _render_service_instance is not None
    return _render_service_instance


def _get_embedding() -> EmbeddingClient:
    assert _embedding_instance is not None
    return _embedding_instance


def _get_repo() -> ArticleRepository:
    assert _repo_instance is not None
    return _repo_instance
