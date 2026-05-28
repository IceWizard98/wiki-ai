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

# Job store condiviso per polling loading page
_job_store: dict = {}


def get_templates() -> Jinja2Templates:
    return Jinja2Templates(directory="app/web/templates")


@router.get("/")
async def home(
    request: Request,
    article_service: ArticleService = Depends(lambda: _get_article_service()),
    templates: Jinja2Templates = Depends(get_templates),
):
    articles = article_service.list_recent(limit=20)
    return templates.TemplateResponse("pages/home.html", {"request": request, "articles": articles})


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

    # Se già esiste → redirect diretto
    repo = _get_repo()
    if repo.exists(slug):
        return RedirectResponse(f"/wiki/{slug}", status_code=302)

    # Altrimenti → avvia generazione + mostra loading
    job_id = str(uuid.uuid4())

    async def _generate_and_propagate():
        article = await article_service.generate(normalized, job_id, _job_store)
        # Propaga backlink in background dopo completamento
        emb = await embedding.embed(f"{article.title} {article.description}")
        await backlink_service.propagate_to_existing(article, emb)

    background_tasks.add_task(_generate_and_propagate)

    return templates.TemplateResponse(
        "pages/loading.html",
        {"request": request, "job_id": job_id, "topic": normalized},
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

    # Embedding per related
    emb = await embedding_client.embed(f"{art.title} {art.description}")
    related = article_service.get_related(emb, exclude_slug=slug, top_k=5)
    backlinks = article_service.get_backlinks(slug)

    return templates.TemplateResponse(
        "pages/article.html",
        {
            "request": request,
            "article": art,
            "body_html": body_html,
            "related": related,
            "backlinks": backlinks,
        },
    )


@router.get("/sitemap.xml")
async def sitemap(settings: Settings = Depends(get_settings)):
    sitemap_path = settings.sitemap_path
    if not sitemap_path.exists():
        raise HTTPException(status_code=404)
    return FileResponse(str(sitemap_path), media_type="application/xml")


@router.get("/api/status/{job_id}")
async def job_status(job_id: str):
    if job_id not in _job_store:
        raise HTTPException(status_code=404, detail="Job non trovato")
    return JSONResponse(_job_store[job_id])


# ─── Singleton accessors (impostati da main.py) ────────────────────────────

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
