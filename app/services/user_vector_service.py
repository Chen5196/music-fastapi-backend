# app/services/user_vector_service.py

import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

# === 模組匯入 ===
from app.crud.crud_vector import VectorRepository
from app.crud.crud_user import get_user_history, get_users
from app.services.song_service import SongService

logger = logging.getLogger(__name__)

class UserVectorService:
    """處理用戶向量相關的業務邏輯，包括推薦歌曲。"""
    
    def __init__(self, db: Session):
        self.vector_repository = VectorRepository()
        self.db = db
        
    def get_recommended_songs(self, user_id: str, limit: int) -> List[Dict[str, Any]]:
        """
        根據用戶 ID 提取推薦歌曲列表。
        :param user_id: 準備提取推薦的用戶 ID。
        :param limit: 推薦歌曲的數量限制。
        :return: 推薦歌曲的詳細資訊列表。
        """
        try:
            # 1. 查詢用戶向量 (移除 await)
            user_vector = self.vector_repository.search_vector_by_user_id(user_id)
            if not user_vector:
                raise ValueError(f"No vector found for user ID: {user_id}. Cannot generate recommendations.")
            
            # 2. 搜尋相似用戶 (移除 await)
            similar_users = self._find_similar_users(user_vector, limit, user_id)
            
            if not similar_users:
                logger.info(f"No similar users found for user ID: {user_id}")
                return []

            # 3. 從相似用戶歷史紀錄中篩選推薦歌曲 (移除 await)
            recommended_song_ids = self._get_recommendations_from_similar_users(user_id, similar_users)
            
            # 根據 limit 參數截取推薦歌曲 ID
            recommended_song_ids = recommended_song_ids[:limit]

            # 4. 獲取推薦歌曲的詳細資訊 (移除 await)
            recommended_songs_details = []
            for song_id in recommended_song_ids:
                song_details = self._fetch_song_details(song_id)
                if song_details:  # 確保歌曲存在
                    # 若 song_details 是 SQLModel / Pydantic 模型，調用 model_dump()；如果是 dict 則直接 append
                    if hasattr(song_details, "model_dump"):
                        recommended_songs_details.append(song_details.model_dump())
                    elif hasattr(song_details, "__dict__"):
                        recommended_songs_details.append(song_details.__dict__)
                    else:
                        recommended_songs_details.append(song_details)
            
            return recommended_songs_details

        except ValueError as ve:
            logger.warning(f"Validation error in get_recommended_songs: {ve}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error while generating recommendations for {user_id}: {e}")
            raise RuntimeError(f"Failed to generate recommendations: {e}")

    def _find_similar_users(self, user_vector: List[float], limit: int, user_id: str) -> List[str]:
        """
        內部方法：在 Qdrant 中搜尋與指定向量相似的用戶。
        """
        # 移除 await，直接呼叫同步方法
        search_result = self.vector_repository.search_similar_users(user_vector, limit + 1)
        
        # 從 Point 中提取 original_id (用戶 ID)，並排除自己
        similar_users = []
        for point in search_result:
            payload = getattr(point, 'payload', {}) or {}
            orig_id = payload.get('original_id')
            if orig_id and orig_id != user_id:
                similar_users.append(orig_id)
        
        return similar_users[:limit]

    def _get_recommendations_from_similar_users(
        self, user_id: str, similar_users_ids: List[str]
    ) -> List[str]:
        """
        內部方法：從相似用戶的歷史紀錄中篩選推薦歌曲。
        """
        # 從 PostgreSQL 獲取當前用戶歷史紀錄 (同步方法，無 await)
        user_history_songs = set(get_user_history(self.db, user_id))
        recommended_songs = set()
        
        for similar_user_id in similar_users_ids:
            # 從 PostgreSQL 獲取相似用戶歷史紀錄
            similar_user_history_songs = set(get_user_history(self.db, similar_user_id))
            
            # 找到相似用戶聽過但用戶未聽過的歌曲
            new_recommendations = similar_user_history_songs - user_history_songs
            recommended_songs.update(new_recommendations)
            
        return list(recommended_songs)

    def _fetch_song_details(self, song_id: str) -> Optional[Any]:
        """
        內部方法：從 PostgreSQL 獲取歌曲詳細資訊。
        """
        song_service = SongService(self.db)
        song_details = song_service.get_song(song_id)
        if not song_details:
            logger.warning(f"Song with ID {song_id} not found in DB.")
            return None
        return song_details

    def get_users(self, skip: int = 0, limit: int = 10) -> List[Dict[str, Any]]:
        """
        獲取所有用戶列表。
        """
        if limit <= 0:
            raise ValueError("Limit must be a positive integer.")

        try:
            return get_users(self.db, skip=skip, limit=limit)
        except Exception as e:
            logger.error(f"An error occurred while fetching users: {e}")
            raise RuntimeError(f"An error occurred while fetching users: {e}")