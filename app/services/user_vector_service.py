# app/services/user_vector_service.py
import logging
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.crud.crud_user import get_user_history, get_users
from app.crud.crud_vector import VectorRepository
from app.services.song_service import SongService

logger = logging.getLogger(__name__)


class UserVectorService:
    """處理用戶向量相關的業務邏輯，包括推薦歌曲。"""

    def __init__(self, db: Session, vector_repository: Optional[VectorRepository] = None):
        self.db = db
        self.song_service = SongService(db)
        self.vector_repository = vector_repository or self._build_vector_repository()

    @staticmethod
    def _build_vector_repository() -> VectorRepository:
        """優先將 config.py 的 Qdrant 設定傳入 VectorRepository（相容無參建構子）。"""
        qdrant_url = (getattr(settings, "VECTOR_DATABASE_URL", "") or "").strip()
        if not qdrant_url or qdrant_url == "http://localhost:6333":
            host = getattr(settings, "QDRANT_HOST", "localhost")
            port = getattr(settings, "QDRANT_PORT", 6333)
            qdrant_url = f"http://{host}:{port}"

        collection_name = (
            getattr(settings, "QDRANT_COLLECTION_NAME", None)
            or getattr(settings, "COLLECTION_NAME_USER_HISTORY", "user_song_vectors")
        )
        api_key = getattr(settings, "QDRANT_API_KEY", None)

        try:
            return VectorRepository(
                url=qdrant_url,
                api_key=api_key,
                collection_name=collection_name,
            )
        except TypeError:
            repo = VectorRepository()
            for attr, val in (
                ("url", qdrant_url),
                ("qdrant_url", qdrant_url),
                ("collection_name", collection_name),
                ("api_key", api_key),
            ):
                if hasattr(repo, attr):
                    setattr(repo, attr, val)
            return repo

    @staticmethod
    def _serialize_song(song_details: Any) -> Dict[str, Any]:
        if isinstance(song_details, dict):
            return dict(song_details)
        if hasattr(song_details, "model_dump"):
            return song_details.model_dump()
        if hasattr(song_details, "__dict__"):
            return {
                k: v for k, v in song_details.__dict__.items() if not k.startswith("_")
            }
        return {"data": song_details}

    def _get_popular_songs_fallback(self, limit: int) -> List[Dict[str, Any]]:
        """Qdrant 不可用或查無向量時的降級方案：改從 SongService 抓熱門歌曲。"""
        for method_name in ("get_popular_songs", "get_top_songs", "list_songs", "get_songs"):
            method = getattr(self.song_service, method_name, None)
            if callable(method):
                try:
                    songs = method(limit=limit) if method_name != "list_songs" else method(skip=0, limit=limit)
                    return [self._serialize_song(s) for s in (songs or [])[:limit]]
                except Exception as exc:
                    logger.warning("SongService.%s fallback failed: %s", method_name, exc)

        # 最後保底：若 SongService 沒有熱門方法，改用既有 get_users 或空清單避免 500
        return []

    def get_recommended_songs(self, user_id: str, limit: int) -> List[Dict[str, Any]]:
        """根據用戶 ID 提取推薦歌曲列表；向量服務異常時降級回傳熱門歌曲。"""
        try:
            user_vector = self.vector_repository.search_vector_by_user_id(user_id)
            if not user_vector:
                logger.warning("No vector found for user ID: %s; falling back to popular songs.", user_id)
                return self._get_popular_songs_fallback(limit)

            similar_users = self._find_similar_users(user_vector, limit, user_id)
            if not similar_users:
                logger.info("No similar users found for user ID: %s; falling back to popular songs.", user_id)
                return self._get_popular_songs_fallback(limit)

            recommended_song_ids = self._get_recommendations_from_similar_users(user_id, similar_users)[:limit]

            recommended_songs_details: List[Dict[str, Any]] = []
            for song_id in recommended_song_ids:
                song_details = self._fetch_song_details(song_id)
                if song_details:
                    recommended_songs_details.append(self._serialize_song(song_details))

            return recommended_songs_details or self._get_popular_songs_fallback(limit)

        except Exception as e:
            logger.warning(
                "Vector recommendation failed for user %s (%s); falling back to popular songs.",
                user_id,
                e,
            )
            return self._get_popular_songs_fallback(limit)

    def _find_similar_users(self, user_vector: List[float], limit: int, user_id: str) -> List[str]:
        search_result = self.vector_repository.search_similar_users(user_vector, limit + 1)
        similar_users: List[str] = []
        for point in search_result:
            payload = getattr(point, "payload", {}) or {}
            orig_id = payload.get("original_id")
            if orig_id and orig_id != user_id:
                similar_users.append(orig_id)
        return similar_users[:limit]

    def _get_recommendations_from_similar_users(
        self, user_id: str, similar_users_ids: List[str]
    ) -> List[str]:
        user_history_songs = set(get_user_history(self.db, user_id))
        recommended_songs = set()

        for similar_user_id in similar_users_ids:
            similar_user_history_songs = set(get_user_history(self.db, similar_user_id))
            recommended_songs.update(similar_user_history_songs - user_history_songs)

        return list(recommended_songs)

    def _fetch_song_details(self, song_id: str) -> Optional[Any]:
        song_details = self.song_service.get_song(song_id)
        if not song_details:
            logger.warning("Song with ID %s not found in DB.", song_id)
            return None
        return song_details

    def get_users(self, skip: int = 0, limit: int = 10) -> List[Dict[str, Any]]:
        if limit <= 0:
            raise ValueError("Limit must be a positive integer.")
        try:
            return get_users(self.db, skip=skip, limit=limit)
        except Exception as e:
            logger.error("An error occurred while fetching users: %s", e)
            raise RuntimeError(f"An error occurred while fetching users: {e}")