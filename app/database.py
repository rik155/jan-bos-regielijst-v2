from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import settings

Path("data").mkdir(exist_ok=True)
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_signature_column() -> None:
    """Voeg de handtekeningkolom toe aan een bestaande SQLite-database."""
    if not settings.database_url.startswith("sqlite"):
        return

    with engine.begin() as connection:
        columns = connection.exec_driver_sql("PRAGMA table_info(regielijsten)").fetchall()
        names = {row[1] for row in columns}
        if "handtekening_data" not in names:
            connection.exec_driver_sql(
                "ALTER TABLE regielijsten ADD COLUMN handtekening_data TEXT DEFAULT ''"
            )
