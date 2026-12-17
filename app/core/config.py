# app/core/config.py
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
  # 指定環境變數檔案和編碼
  model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

  PROJECT_NAME: str = "Music API"
  VERSION: str = "1.0.0"
  API_STR: str = "/api"
  VECTOR_DATABASE_URL: str = "http://localhost:6333"
  COLLECTION_NAME_SONG: str = "song_features"
  COLLECTION_NAME_USER_HISTORY: str = "user_song_vectors"
  # 從環境變數讀取資料庫憑證
  DATABASE_USERNAME: str
  DATABASE_PASSWORD: str
  DATABASE_HOST: str = "localhost"
  DATABASE_PORT: int = 5432
  DATABASE_NAME: str = "music_database"

  # 動態構建 DATABASE_URL
  @property
  def DATABASE_URL(self) -> str:
    return (
        f"postgresql://{self.DATABASE_USERNAME}:{self.DATABASE_PASSWORD}@"
        f"{self.DATABASE_HOST}:{self.DATABASE_PORT}/"
        f"{self.DATABASE_NAME}"
    )
  #DATABASE_URL: str
    
    # 補上 Qdrant 相關欄位宣告
  QDRANT_HOST: str = "localhost"
  QDRANT_PORT: int = 6333
  QDRANT_COLLECTION_NAME: str = "user_song_vectors"  # <--- 務必加上這一行！

    # 設定允許或忽略額外的環境變數
  model_config = SettingsConfigDict(
      env_file=".env",
      env_file_encoding="utf-8",
      extra="ignore"  # 避免未定義變數直接引發 ValidationError
    )

def get_settings():
    return Settings()

settings = get_settings()