import os
import ssl

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")

if os.getenv("DB_HOST"):

    database_url = URL.create(
        "mysql+pymysql",
        username=os.environ["DB_USERNAME"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "4000")),
        database=os.environ["DB_NAME"]
    )

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={
            "ssl": ssl.create_default_context()
        }
    )

else:

    database_url = URL.create(
        "sqlite",
        database=str(BASE_DIR / "data" / "demandlens.db")
    )

    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False}
    )


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def get_db():

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
