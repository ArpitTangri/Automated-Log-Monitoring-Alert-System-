from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
import os

_engine = None
_session_factory = None


def get_database_url():
    """Get database URL from environment or use default SQLite."""
    return os.environ.get("DATABASE_URL", "sqlite:///logs.db")


def init_database(db_url=None):
    """Initialize the database engine and session factory."""
    global _engine, _session_factory

    if db_url is None:
        db_url = get_database_url()

    # Handle SQLite-specific parameters
    connect_args = {}
    if db_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        poolclass = StaticPool
        _engine = create_engine(
            db_url,
            connect_args=connect_args,
            poolclass=poolclass
        )
    else:
        _engine = create_engine(db_url, pool_pre_ping=True)

    _session_factory = scoped_session(
        sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    )

    return _engine


def get_engine():
    """Get the current database engine, initializing if needed."""
    global _engine
    if _engine is None:
        init_database()
    return _engine


def get_session():
    """Get a new database session."""
    global _session_factory
    if _session_factory is None:
        init_database()
    return _session_factory()


@contextmanager
def session_scope():
    """Provide a transactional scope around a series of operations."""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def create_tables():
    """Create all tables defined in models."""
    from .models import Base
    get_engine()
    Base.metadata.create_all(bind=_engine)


def drop_tables():
    """Drop all tables defined in models."""
    from .models import Base
    get_engine()
    Base.metadata.drop_all(bind=_engine)
