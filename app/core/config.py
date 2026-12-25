from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "Music API"
    VERSION: str = "1.0.0"
    API_STR: str = "/api"

    # 向量資料庫（雲端/Docker 部署時務必在環境變數覆寫，不要留 localhost）
    VECTOR_DATABASE_URL: str = "http://localhost:6333"
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_API_KEY: str | None = None
    COLLECTION_NAME_SONG: str = "song_features"
    COLLECTION_NAME_USER_HISTORY: str = "user_song_vectors"
    QDRANT_COLLECTION_NAME: str = "user_song_vectors"

    # PostgreSQL（雲端部署時由環境變數覆寫 DATABASE_HOST / DATABASE_USERNAME / DATABASE_PASSWORD）
    DATABASE_USERNAME: str
    DATABASE_PASSWORD: str
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "music_database"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql://{self.DATABASE_USERNAME}:{self.DATABASE_PASSWORD}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        )

    @property
    def resolved_qdrant_url(self) -> str:
        if self.VECTOR_DATABASE_URL and self.VECTOR_DATABASE_URL != "http://localhost:6333":
            return self.VECTOR_DATABASE_URL.rstrip("/")
        return f"http://{self.QDRANT_HOST}:{self.QDRANT_PORT}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()