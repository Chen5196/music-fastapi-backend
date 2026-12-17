# app/core/vector_store.py

from qdrant_client import QdrantClient
from app.core.config import settings

class VectorStore:
    """
    Qdrant 向量資料庫連線管理類別。
    """
    def __init__(self):
        # 初始化 Qdrant 客戶端，連接到指定 URL
        self.client = QdrantClient(
            url=settings.VECTOR_DATABASE_URL,
        )

    async def close(self):
        """
        非同步關閉 Qdrant 客戶端連線。
        """
        # 確保在應用程式關閉時釋放資源
        if self.client:
            await self.client.close()