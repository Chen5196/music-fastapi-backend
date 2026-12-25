# app/crud/crud_vector.py
from urllib.parse import urlparse
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from app.core.config import settings


class VectorRepository:
    def __init__(
        self,
        url: str | None = None,
        api_key: str | None = None,
        collection_name: str | None = None,
    ):
        resolved_url = (url or getattr(settings, "VECTOR_DATABASE_URL", "") or "").strip()
        resolved_api_key = api_key if api_key is not None else getattr(settings, "QDRANT_API_KEY", None)
        self.collection_name = (
            collection_name
            or getattr(settings, "QDRANT_COLLECTION_NAME", None)
            or getattr(settings, "COLLECTION_NAME_USER_HISTORY", "user_song_vectors")
        )

        if resolved_url and resolved_url != "http://localhost:6333":
            parsed = urlparse(resolved_url)
            if parsed.scheme in ("http", "https") and parsed.hostname:
                self.client = QdrantClient(
                    url=resolved_url.rstrip("/"),
                    api_key=resolved_api_key,
                    check_compatibility=False,
                    timeout=3.0,
                )
            else:
                self.client = QdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT,
                    api_key=resolved_api_key,
                    check_compatibility=False,
                    timeout=3.0,
                )
        else:
            self.client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT,
                api_key=resolved_api_key,
                check_compatibility=False,
                timeout=3.0,
            )

    def search_vector_by_user_id(self, user_id: str):
        """依據 user_id 從 Qdrant 取得對應的向量"""
        results, _ = self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=Filter(
                must=[FieldCondition(key="original_id", match=MatchValue(value=user_id))]
            ),
            limit=1,
            with_vectors=True,
        )
        if results and results[0].vector:
            return results[0].vector
        return None

    def search_similar_users(self, query_vector: list, limit: int):
        """依據向量搜尋 Qdrant 中相似的使用者"""
        if hasattr(self.client, "search"):
            return self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit,
            )
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
        )
        return response.points