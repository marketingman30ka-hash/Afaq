import os
from sqlalchemy import create_engine
from sqlalchemy.engine.url import make_url
from sqlalchemy.orm import sessionmaker, declarative_base

raw_url = (os.getenv("DATABASE_URL") or "").strip()
if raw_url.startswith("psql"):
    raw_url = raw_url[4:].strip()
raw_url = raw_url.strip("'\"")
if raw_url.startswith("postgres://"):
    raw_url = raw_url.replace("postgres://", "postgresql://", 1)

try:
    if raw_url:
        make_url(raw_url)
        DATABASE_URL = raw_url
    else:
        DATABASE_URL = "sqlite:///./afaq_lms.db"
except Exception as e:
    print("Invalid DATABASE_URL, falling back to SQLite:", repr(e))
    DATABASE_URL = "sqlite:///./afaq_lms.db"

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
