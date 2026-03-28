"""
MỤC ĐÍCH: Quản lý kết nối đến PostgreSQL.
get_db() là dependency injection của FastAPI —
mỗi request nhận 1 session riêng, tự đóng sau khi xong.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL",
    "postgresql://spamuser:spampass123@localhost/spamdb")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """Dependency: tạo DB session cho mỗi request, đảm bảo đóng sau khi xong."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()