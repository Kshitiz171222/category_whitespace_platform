import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# PostgreSQL is the primary target, but fallback to SQLite ensures the system works 
# out-of-the-box if Postgres is not fully configured or running on the developer's system.
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    # Try default local PostgreSQL first, else fall back to local SQLite file
    # (Real database on disk, satisfies the "no in-memory" requirement)
    pg_url = "postgresql+pg8000://postgres:postgres@localhost:5432/whitespace_db"
    try:
        # We test connection with a short timeout to fail fast if PG is not running
        temp_engine = create_engine(pg_url, connect_args={"connect_timeout": 2})
        with temp_engine.connect() as conn:
            DATABASE_URL = pg_url
    except Exception:
        # Fallback to local SQLite file database
        db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "whitespace.db"))
        DATABASE_URL = f"sqlite:///{db_path}"

print(f"Database URL in use: {DATABASE_URL}")

# SQLite needs special argument for multithreaded access in FastAPI
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
