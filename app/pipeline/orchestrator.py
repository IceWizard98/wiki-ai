import asyncio
from datetime import datetime

from app.config import Settings, get_writer_model, get_fast_model
from app.domain.article import Article
from app.pipeline.steps import (
    TitleSlugStep,
    OutlineStep,
    SectionWriterStep,
    MetadataStep,
    ForwardLinkerStep,
    CandidateArticle,
)
from app.ports.article_repository import ArticleRepository
from app.ports.article_storage import ArticleStorage
from app.ports.embedding_client import EmbeddingClient
from app.ports.llm_client import LLMClient
from app.ports.sitemap_writer import SitemapWriter
from app.services.render_service import extract_wikilinks
from app.services.slug_service import slugify_topic, ensure_unique


class ArticlePipeline:
    def __init__(
        self,
        llm: LLMClient,          # modello principale (writer)
        llm_fast: LLMClient,     # modello veloce (metadata, linker)
        embedding: EmbeddingClient,
        repo: ArticleRepository,
        storage: ArticleStorage,
        sitemap: SitemapWriter,
        settings: Settings,
    ) -> None:
        self._llm = llm
        self._llm_fast = llm_fast
        self._embedding = embedding
        self._repo = repo
        self._storage = storage
        self._sitemap = sitemap
        self._settings = settings

    def _update_job(self, job_store: dict, job_id: str, **kwargs) -> None:
        if job_id in job_store:
            job_store[job_id].update(kwargs)

    async def generate(self, topic: str, job_id: str, job_store: dict) -> Article:
        job_store[job_id] = {"status": "running", "step": "title", "progress": 0}
        try:
            return await self._generate(topic, job_id, job_store)
        except Exception as e:
            job_store[job_id] = {"status": "error", "error": str(e)}
            raise

    async def _generate(self, topic: str, job_id: str, job_store: dict) -> Article:
        # Step 1: Titolo e slug
        self._update_job(job_store, job_id, step="title", progress=5)
        title_result = await TitleSlugStep(self._llm_fast).run(topic)
        title = title_result.title
        slug_raw = slugify_topic(title_result.slug or title)
        slug = ensure_unique(slug_raw, self._repo.exists)

        # Articolo già esistente → ritorna direttamente
        if self._repo.exists(slug):
            article = self._repo.get(slug)
            self._update_job(job_store, job_id, status="completed", step="done", progress=100, slug=slug)
            return article

        # Step 2: Outline
        self._update_job(job_store, job_id, step="outline", progress=15)
        outline = await OutlineStep(self._llm).run(title)
        outline.slug = slug

        # Step 3: Scrittura sezioni in parallelo (con semaphore)
        self._update_job(job_store, job_id, step="sections", progress=25)
        sem = asyncio.Semaphore(self._settings.section_parallelism)
        writer_step = SectionWriterStep(self._llm)

        async def _write_section(section):
            async with sem:
                return await writer_step.run(title, outline, section)

        section_texts = await asyncio.gather(*[_write_section(s) for s in outline.sezioni])

        # Componi il corpo completo con intestazioni di sezione
        body_parts = []
        for section, text in zip(outline.sezioni, section_texts):
            body_parts.append(f"## {section.titolo}\n\n{text.strip()}")
        body_draft = "\n\n".join(body_parts)

        # Step 4: Metadata
        self._update_job(job_store, job_id, step="metadata", progress=65)
        metadata = await MetadataStep(self._llm_fast).run(title, body_draft)

        # Step 5: Embedding
        self._update_job(job_store, job_id, step="embedding", progress=72)
        embed_text = f"{title} {metadata.description} {body_draft[:1000]}"
        embedding = await self._embedding.embed(embed_text)

        # Step 6: Vector search per forward linking
        self._update_job(job_store, job_id, step="linking", progress=78)
        similar = self._repo.find_similar(embedding, top_k=self._settings.forward_linker_topk, exclude_slug=slug)
        candidates = [
            CandidateArticle(slug=a.slug, title=a.title, description=a.description)
            for a, _ in similar
        ]
        body_linked = await ForwardLinkerStep(self._llm_fast).run(body_draft, candidates)

        # Step 7: Costruisci Article domain object
        now = datetime.now()
        article = Article(
            slug=slug,
            title=title,
            description=metadata.description,
            tags=metadata.tags,
            body_md=body_linked,
            created_at=now,
            updated_at=now,
        )

        # Step 8: Salvataggio
        self._update_job(job_store, job_id, step="saving", progress=88)
        self._storage.write(slug, body_linked)
        self._repo.save(article, embedding)

        # Step 9: Aggiorna tabella links
        links = extract_wikilinks(body_linked)
        self._repo.update_links(slug, links)

        # Step 10: Aggiorna sitemap
        self._sitemap.add(slug, title, now)

        # Done
        self._update_job(job_store, job_id, status="completed", step="done", progress=100, slug=slug)
        return article
