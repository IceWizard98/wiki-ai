from app.config import Settings
from app.domain.article import Article
from app.pipeline.steps import BackwardLinkerStep
from app.ports.article_repository import ArticleRepository
from app.ports.article_storage import ArticleStorage
from app.ports.embedding_client import EmbeddingClient
from app.ports.llm_client import LLMClient
from app.services.render_service import extract_wikilinks


class BacklinkService:
    def __init__(
        self,
        llm_fast: LLMClient,
        embedding: EmbeddingClient,
        repo: ArticleRepository,
        storage: ArticleStorage,
        settings: Settings,
    ) -> None:
        self._llm_fast = llm_fast
        self._embedding = embedding
        self._repo = repo
        self._storage = storage
        self._settings = settings

    @staticmethod
    def _title_root(title: str) -> str:
        """Return lowercase 4-char root of title for substring pre-screening."""
        return title.lower()[:4]

    async def propagate_to_existing(self, new_article: Article, new_embedding: list[float]) -> None:
        # find existing articles related to the new one
        candidates = self._repo.find_similar(
            new_embedding,
            top_k=self._settings.backlink_topk,
            exclude_slug=new_article.slug,
        )

        step = BackwardLinkerStep(self._llm_fast)
        root = self._title_root(new_article.title)

        for candidate_article, _score in candidates:
            if not self._storage.exists(candidate_article.slug):
                continue

            existing_body = self._storage.read(candidate_article.slug)

            # Pre-screen: skip LLM call if title root not in body
            if root not in existing_body.lower():
                continue

            updated_body = await step.run(
                existing_body_md=existing_body,
                new_article_slug=new_article.slug,
                new_article_title=new_article.title,
                new_article_description=new_article.description,
            )

            if updated_body is None:
                continue

            # update storage and DB
            self._storage.write(candidate_article.slug, updated_body)
            self._storage.invalidate_cache(candidate_article.slug)
            self._repo.update_body(candidate_article.slug, updated_body)

            # update links table with new wikilinks
            new_links = extract_wikilinks(updated_body)
            self._repo.update_links(candidate_article.slug, new_links)
