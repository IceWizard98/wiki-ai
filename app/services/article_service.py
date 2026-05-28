from app.domain.article import Article
from app.pipeline.orchestrator import ArticlePipeline
from app.ports.article_repository import ArticleRepository
from app.services.backlink_service import BacklinkService


class ArticleService:
    def __init__(
        self,
        pipeline: ArticlePipeline,
        backlink_service: BacklinkService,
        repo: ArticleRepository,
    ) -> None:
        self._pipeline = pipeline
        self._backlink_service = backlink_service
        self._repo = repo

    async def generate(self, topic: str, job_id: str, job_store: dict) -> Article:
        return await self._pipeline.generate(topic, job_id, job_store)

    def get(self, slug: str) -> Article | None:
        return self._repo.get(slug)

    def list_recent(self, limit: int = 20) -> list[Article]:
        return self._repo.list_recent(limit)

    def get_related(self, embedding: list[float], exclude_slug: str, top_k: int = 5) -> list[Article]:
        results = self._repo.find_similar(embedding, top_k=top_k + 1, exclude_slug=exclude_slug)
        return [a for a, _ in results[:top_k]]

    def get_backlinks(self, slug: str) -> list[Article]:
        return self._repo.get_backlinks(slug)

    def get_random(self) -> Article | None:
        articles = self._repo.list_recent(limit=100)
        if not articles:
            return None
        import random
        return random.choice(articles)
