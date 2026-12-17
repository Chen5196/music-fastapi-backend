# app/core/database.py
from sqlmodel import Session, create_engine
from app.core.config import settings  # 從 config.py 中導入設定

# 根據 settings.DATABASE_URL 建立 SQLModel 的資料庫引擎
# engine 就像是資料庫的「入口」，所有查詢都會透過它執行。
engine = create_engine(settings.DATABASE_URL)


def get_session():
  """提供一個資料庫會話 (Session) 的依賴注入函式。

  每次有需要使用資料庫的地方，都能透過 Depends(get_session) 取得一個資
  料庫連線， 且會話在使用完畢後會自動關閉，確保資源釋放和安全。
  """
  with Session(engine) as session:
    yield session