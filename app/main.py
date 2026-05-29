from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.adapters.embedding import create_embedding_client
from app.adapters.llm import create_llm_client
from app.adapters.persistence.sqlite_article_repo import SQLiteArticleRepo
from app.adapters.sitemap.xml_sitemap_writer import XmlSitemapWriter
from app.adapters.storage.filesystem_storage import FilesystemStorage
from app.config import get_settings, get_writer_model, get_fast_model
from app.pipeline.orchestrator import ArticlePipeline
from app.services.article_service import ArticleService
from app.services.backlink_service import BacklinkService
from app.services.render_service import RenderService
from app.web.routes import router, set_services


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    # Create required directories
    settings.pages_dir.mkdir(parents=True, exist_ok=True)
    (settings.pages_dir / ".cache").mkdir(exist_ok=True)
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.sitemap_path.parent.mkdir(parents=True, exist_ok=True)

    # Adapters
    repo = SQLiteArticleRepo(settings.db_path, settings.embedding_dim)
    storage = FilesystemStorage(settings.pages_dir)
    sitemap = XmlSitemapWriter(settings.sitemap_path, settings.site_base_url)
    sitemap.ensure_static_pages()
    embedding = create_embedding_client(settings)

    llm_main = create_llm_client(settings, model_override=get_writer_model(settings))
    llm_fast = create_llm_client(settings, model_override=get_fast_model(settings))

    # Pipeline
    pipeline = ArticlePipeline(
        llm=llm_main,
        llm_fast=llm_fast,
        embedding=embedding,
        repo=repo,
        storage=storage,
        sitemap=sitemap,
        settings=settings,
    )

    # Services
    backlink_svc = BacklinkService(
        llm_fast=llm_fast,
        embedding=embedding,
        repo=repo,
        storage=storage,
        settings=settings,
    )
    article_svc = ArticleService(pipeline=pipeline, backlink_service=backlink_svc, repo=repo)
    render_svc = RenderService(storage=storage, repo=repo)

    # Inject into routes
    set_services(article_svc, backlink_svc, render_svc, embedding, repo)

    yield  # app running


def create_app() -> FastAPI:
    app = FastAPI(title="WikiAI", lifespan=lifespan)

    # Static files
    static_path = Path("static")
    if static_path.exists():
        app.mount("/static", StaticFiles(directory="static"), name="static")

    # Routes
    app.include_router(router)

    # 404 handler
    templates = Jinja2Templates(directory="app/web/templates")

    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc):
        return templates.TemplateResponse(
            request, "errors/404.html", status_code=404
        )

    return app


app = create_app()
