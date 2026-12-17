from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base


def make_session_factory(url: str):
    engine = create_engine(url, pool_pre_ping=True)
    Base.metadata.create_all(engine)   # swap for Alembic migrations later
    return sessionmaker(engine, expire_on_commit=False)
