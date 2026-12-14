from collections.abc import Generator
from pathlib import Path

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


def create_database_engine() -> Engine:
    """Create the SQLAlchemy database engine."""

    database_url = make_url(settings.database_url)
    connect_args: dict[str, object] = {}

    if database_url.get_backend_name() == "sqlite":
        connect_args["check_same_thread"] = False

        if database_url.database and database_url.database != ":memory:":
            Path(database_url.database).parent.mkdir(
                parents=True,
                exist_ok=True,
            )

    engine = create_engine(
        settings.database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )

    if database_url.get_backend_name() == "sqlite":

        @event.listens_for(engine, "connect")
        def enable_sqlite_foreign_keys(
            dbapi_connection: object,
            _: object,
        ) -> None:
            """Enable SQLite foreign-key enforcement."""

            cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = create_database_engine()

SessionFactory = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session]:
    """Provide a database session to a FastAPI request."""

    with SessionFactory() as session:
        yield session


def check_database_connection() -> None:
    """Verify that the configured database is reachable."""

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
