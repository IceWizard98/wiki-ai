import json
import sqlite3
from datetime import datetime
from pathlib import Path

import sqlite_vec

from app.domain.article import Article
from app.ports.article_repository import ArticleRepository


def _conn(db_path: Path, embedding_dim: int) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    return conn


class SQLiteArticleRepo:
    def __init__(self, db_path: Path, embedding_dim: int) -> None:
        self._db_path = db_path
        self._dim = embedding_dim
        self._init_db()

    def _init_db(self) -> None:
        with _conn(self._db_path, self._dim) as conn:
            conn.executescript(f"""
                CREATE TABLE IF NOT EXISTS articles (
                    slug TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    tags TEXT DEFAULT '[]',
                    body_md TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE VIRTUAL TABLE IF NOT EXISTS articles_vec USING vec0(
                    embedding float[{self._dim}]
                );

                CREATE TABLE IF NOT EXISTS article_vec_index (
                    slug TEXT PRIMARY KEY,
                    rowid INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS links (
                    source_slug TEXT NOT NULL,
                    target_slug TEXT NOT NULL,
                    anchor TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (source_slug, target_slug, anchor),
                    FOREIGN KEY (source_slug) REFERENCES articles(slug) ON DELETE CASCADE,
                    FOREIGN KEY (target_slug) REFERENCES articles(slug) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_links_target ON links(target_slug);
                CREATE INDEX IF NOT EXISTS idx_articles_created ON articles(created_at DESC);
            """)

    def _row_to_article(self, row: sqlite3.Row) -> Article:
        return Article(
            slug=row["slug"],
            title=row["title"],
            description=row["description"] or "",
            tags=json.loads(row["tags"] or "[]"),
            body_md=row["body_md"] or "",
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def save(self, article: Article, embedding: list[float]) -> None:
        now = datetime.now().isoformat()
        with _conn(self._db_path, self._dim) as conn:
            conn.execute(
                """INSERT OR REPLACE INTO articles (slug, title, description, tags, body_md, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    article.slug,
                    article.title,
                    article.description,
                    json.dumps(article.tags, ensure_ascii=False),
                    article.body_md,
                    article.created_at.isoformat(),
                    article.updated_at.isoformat(),
                ),
            )
            # Insert embedding in vec table
            conn.execute("INSERT INTO articles_vec(embedding) VALUES (?)", (sqlite_vec.serialize_float32(embedding),))
            rowid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            conn.execute(
                "INSERT OR REPLACE INTO article_vec_index (slug, rowid) VALUES (?, ?)",
                (article.slug, rowid),
            )

    def get(self, slug: str) -> Article | None:
        with _conn(self._db_path, self._dim) as conn:
            row = conn.execute("SELECT * FROM articles WHERE slug = ?", (slug,)).fetchone()
            return self._row_to_article(row) if row else None

    def list_recent(self, limit: int = 20) -> list[Article]:
        with _conn(self._db_path, self._dim) as conn:
            rows = conn.execute(
                "SELECT * FROM articles ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
            return [self._row_to_article(r) for r in rows]

    def list_slugs(self) -> set[str]:
        with _conn(self._db_path, self._dim) as conn:
            rows = conn.execute("SELECT slug FROM articles").fetchall()
            return {r["slug"] for r in rows}

    def find_similar(
        self, embedding: list[float], top_k: int = 10, exclude_slug: str | None = None
    ) -> list[tuple[Article, float]]:
        with _conn(self._db_path, self._dim) as conn:
            # sqlite-vec KNN query
            vec_rows = conn.execute(
                """SELECT avi.slug, av.distance
                   FROM articles_vec av
                   JOIN article_vec_index avi ON av.rowid = avi.rowid
                   WHERE av.embedding MATCH ? AND k = ?
                   ORDER BY av.distance""",
                (sqlite_vec.serialize_float32(embedding), top_k + (1 if exclude_slug else 0)),
            ).fetchall()

            results = []
            for row in vec_rows:
                slug = row["slug"]
                if slug == exclude_slug:
                    continue
                article = self.get(slug)
                if article and len(results) < top_k:
                    results.append((article, row["distance"]))
            return results

    def update_links(self, source_slug: str, links: list[tuple[str, str]]) -> None:
        with _conn(self._db_path, self._dim) as conn:
            conn.execute("DELETE FROM links WHERE source_slug = ?", (source_slug,))
            if links:
                conn.executemany(
                    "INSERT OR IGNORE INTO links (source_slug, target_slug, anchor) VALUES (?, ?, ?)",
                    [(source_slug, target, anchor) for target, anchor in links],
                )

    def get_backlinks(self, slug: str) -> list[Article]:
        with _conn(self._db_path, self._dim) as conn:
            rows = conn.execute(
                """SELECT a.* FROM articles a
                   JOIN links l ON l.source_slug = a.slug
                   WHERE l.target_slug = ?
                   ORDER BY a.created_at DESC""",
                (slug,),
            ).fetchall()
            return [self._row_to_article(r) for r in rows]

    def update_body(self, slug: str, new_body_md: str) -> None:
        with _conn(self._db_path, self._dim) as conn:
            conn.execute(
                "UPDATE articles SET body_md = ?, updated_at = ? WHERE slug = ?",
                (new_body_md, datetime.now().isoformat(), slug),
            )

    def exists(self, slug: str) -> bool:
        with _conn(self._db_path, self._dim) as conn:
            row = conn.execute("SELECT 1 FROM articles WHERE slug = ?", (slug,)).fetchone()
            return row is not None

    def invalidate_cache(self, slug: str) -> None:
        # No-op: cache invalidation is handled by FilesystemStorage
        pass

    def search_by_prefix(self, query: str, limit: int = 8) -> list[Article]:
        pattern = f"{query}%"
        with _conn(self._db_path, self._dim) as conn:
            rows = conn.execute(
                """SELECT * FROM articles
                   WHERE title LIKE ? OR slug LIKE ?
                   ORDER BY created_at DESC LIMIT ?""",
                (pattern, pattern, limit),
            ).fetchall()
            return [self._row_to_article(r) for r in rows]

    def list_by_tag(self, tag: str, limit: int = 100) -> list[Article]:
        with _conn(self._db_path, self._dim) as conn:
            rows = conn.execute(
                """SELECT a.* FROM articles a, json_each(a.tags) t
                   WHERE t.value = ?
                   ORDER BY a.created_at DESC LIMIT ?""",
                (tag, limit),
            ).fetchall()
            return [self._row_to_article(r) for r in rows]

    def top_tags(self, limit: int = 20) -> list[tuple[str, int]]:
        with _conn(self._db_path, self._dim) as conn:
            rows = conn.execute(
                """SELECT json_each.value as tag, COUNT(*) as cnt
                   FROM articles, json_each(tags)
                   GROUP BY tag ORDER BY cnt DESC LIMIT ?""",
                (limit,),
            ).fetchall()
            return [(r["tag"], r["cnt"]) for r in rows]

    def list_all(self) -> list[Article]:
        with _conn(self._db_path, self._dim) as conn:
            rows = conn.execute("SELECT * FROM articles ORDER BY title ASC").fetchall()
            return [self._row_to_article(r) for r in rows]
