"""Create all database tables. Run with: python -m app.init_db"""
import app.models  # noqa: F401  (registers every model on Base.metadata)
from app.database import Base, engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    print("[OK] Database tables created successfully!")


if __name__ == "__main__":
    init_db()
