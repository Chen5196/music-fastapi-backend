# app/crud/crud_vector.py

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from app.core.config import settings

class VectorRepository:
    def __init__(self):
        # 1. 初始化同步 QdrantClient
        self.client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
            check_compatibility=False
        )
        self.collection_name = settings.QDRANT_COLLECTION_NAME

    # ❌ 原本：async def search_vector_by_user_id(self, user_id: str):
    # ✅ 改為：一般同步 def
    def search_vector_by_user_id(self, user_id: str):
        """依據 user_id 從 Qdrant 取得對應的向量"""
        results, _ = self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=Filter(
                must=[FieldCondition(key="original_id", match=MatchValue(value=user_id))]
            ),
            limit=1,
            with_vectors=True
        )
        if results and results[0].vector:
            return results[0].vector
        return None

    # ❌ 原本：async def search_similar_users(self, query_vector: list, limit: int):
    # ✅ 改為：一般同步 def
    def search_similar_users(self, query_vector: list, limit: int):
        """依據向量搜尋 Qdrant 中相似的使用者"""
        if hasattr(self.client, "search"):
            return self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit
            )
        else:
            response = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                limit=limit
            )
            return response.points