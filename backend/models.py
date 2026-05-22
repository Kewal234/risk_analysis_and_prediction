"""Database models for RapidQuake."""

from datetime import datetime
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'earthquake.db'}")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Earthquake(Base):
    """USGS earthquake record with Random Forest risk classification."""

    __tablename__ = "earthquakes"

    id = Column(Integer, primary_key=True, index=True)
    usgs_id = Column(String(50), unique=True, index=True)
    magnitude = Column(Float, index=True)
    depth = Column(Float)
    latitude = Column(Float, index=True)
    longitude = Column(Float, index=True)
    location = Column(String(255))
    timestamp = Column(DateTime, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_high_risk = Column(Boolean, default=False)
    ai_risk_level = Column(String(20), default="LOW")
    confidence = Column(Float, default=0.0)

    def __repr__(self):
        return (
            f"<Earthquake(magnitude={self.magnitude}, "
            f"location={self.location}, timestamp={self.timestamp})>"
        )


def init_db():
    """Create database tables if they do not already exist."""
    Base.metadata.create_all(bind=engine)
    print("Database initialized")


def get_db():
    """Provide a database session for FastAPI dependencies."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
