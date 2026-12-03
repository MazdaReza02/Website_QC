import os
import sys
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from core.config import settings

Base = declarative_base()


def get_engine():
    target_url = settings.database_url
    if target_url.startswith("sqlite"):
        return create_engine(
            target_url,
            connect_args={"check_same_thread": False}
        )
    
    # Try connecting to MySQL with 2-second timeout
    try:
        eng = create_engine(target_url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"[OK] Connected to MySQL database successfully.")
        return eng
    except Exception as e:
        print(f"[WARNING] Gagal terhubung ke MySQL ({e}).")
        fallback_sqlite = "sqlite:///./amel_qc.db"
        print(f"[INFO] Menggunakan fallback SQLite: {fallback_sqlite}")
        return create_engine(
            fallback_sqlite,
            connect_args={"check_same_thread": False}
        )


engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), default="operator")  # "admin" or "operator"
    created_at = Column(DateTime, default=datetime.utcnow)


class InspectionLog(Base):
    __tablename__ = "inspection_logs"

    id = Column(Integer, primary_key=True, index=True)
    image_filename = Column(String(255), nullable=False)
    prediction = Column(String(50), nullable=False)   # "Normal" or "Defect"
    confidence = Column(Float, nullable=False)
    features = Column(Text, nullable=True)        # JSON string of features
    created_at = Column(DateTime, default=datetime.utcnow)
    operator_name = Column(String(100), default="Operator")


class DatasetItem(Base):
    __tablename__ = "dataset_items"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    label = Column(String(50), nullable=False)        # "normal" or "defect"
    filepath = Column(String(500), nullable=False)
    added_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(String(500), nullable=True)


def seed_default_users(db):
    from core.security import hash_password
    count = db.query(User).count()
    if count == 0:
        default_users = [
            User(
                username="admin",
                password_hash=hash_password("admin123"),
                full_name="Administrator QC",
                role="admin",
                created_at=datetime.utcnow()
            ),
            User(
                username="fajril",
                password_hash=hash_password("fajril123"),
                full_name="Fajril Kemal",
                role="admin",
                created_at=datetime.utcnow()
            ),
            User(
                username="operator",
                password_hash=hash_password("operator123"),
                full_name="Operator QC",
                role="operator",
                created_at=datetime.utcnow()
            ),
        ]
        db.add_all(default_users)
        db.commit()
        print("[OK] Default users seeded: admin/admin123, fajril/fajril123, operator/operator123")


def create_tables():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_default_users(db)
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
