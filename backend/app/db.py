from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import get_settings


settings = get_settings()


class Base(DeclarativeBase):
    pass


connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_sqlite_columns() -> None:
    if not settings.database_url.startswith("sqlite"):
        return

    inspector = inspect(engine)
    if "albums" in inspector.get_table_names():
        album_columns = {column["name"] for column in inspector.get_columns("albums")}
        with engine.begin() as connection:
            if "cover_image_id" not in album_columns:
                connection.execute(text("ALTER TABLE albums ADD COLUMN cover_image_id VARCHAR"))
            if "image_count" not in album_columns:
                connection.execute(text("ALTER TABLE albums ADD COLUMN image_count INTEGER DEFAULT 0"))
            if "is_home_board" not in album_columns:
                connection.execute(text("ALTER TABLE albums ADD COLUMN is_home_board BOOLEAN DEFAULT 0"))

    if "image_assets" in inspector.get_table_names():
        image_columns = {column["name"] for column in inspector.get_columns("image_assets")}
        migration_sql = {
            "medium": "ALTER TABLE image_assets ADD COLUMN medium VARCHAR DEFAULT 'polaroid'",
            "develop_stage": "ALTER TABLE image_assets ADD COLUMN develop_stage VARCHAR DEFAULT 'queued'",
            "develop_pipeline": "ALTER TABLE image_assets ADD COLUMN develop_pipeline VARCHAR DEFAULT 'polaroid_reveal'",
            "film_preset": "ALTER TABLE image_assets ADD COLUMN film_preset VARCHAR DEFAULT ''",
            "negative_url_local": "ALTER TABLE image_assets ADD COLUMN negative_url_local VARCHAR DEFAULT ''",
            "negative_url_object": "ALTER TABLE image_assets ADD COLUMN negative_url_object VARCHAR DEFAULT ''",
            "is_favorite": "ALTER TABLE image_assets ADD COLUMN is_favorite BOOLEAN DEFAULT 0",
            "deleted_at": "ALTER TABLE image_assets ADD COLUMN deleted_at DATETIME",
            "captured_at": "ALTER TABLE image_assets ADD COLUMN captured_at DATETIME",
            "frame_applied_at": "ALTER TABLE image_assets ADD COLUMN frame_applied_at DATETIME",
            "home_state": "ALTER TABLE image_assets ADD COLUMN home_state VARCHAR DEFAULT 'processing'",
            "board_id": "ALTER TABLE image_assets ADD COLUMN board_id VARCHAR",
            "process_batch_id": "ALTER TABLE image_assets ADD COLUMN process_batch_id VARCHAR",
            "roll_type": "ALTER TABLE image_assets ADD COLUMN roll_type VARCHAR",
            "roll_frame_index": "ALTER TABLE image_assets ADD COLUMN roll_frame_index INTEGER",
            "placed_at": "ALTER TABLE image_assets ADD COLUMN placed_at DATETIME",
            "recycled_at": "ALTER TABLE image_assets ADD COLUMN recycled_at DATETIME",
        }
        with engine.begin() as connection:
            for column, sql in migration_sql.items():
                if column not in image_columns:
                    connection.execute(text(sql))

    if "process_batches" in inspector.get_table_names():
        batch_columns = {column["name"] for column in inspector.get_columns("process_batches")}
        batch_migration_sql = {
            "active_stage": "ALTER TABLE process_batches ADD COLUMN active_stage VARCHAR DEFAULT 'queued'",
            "progress": "ALTER TABLE process_batches ADD COLUMN progress FLOAT DEFAULT 0.0",
        }
        with engine.begin() as connection:
            for column, sql in batch_migration_sql.items():
                if column not in batch_columns:
                    connection.execute(text(sql))


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
