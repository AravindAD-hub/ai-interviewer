from datetime import datetime
from sqlalchemy import Column, DateTime, String
from app.db.database import Base


class Account(Base):
    __tablename__ = "accounts"

    id = Column(String, primary_key=True)
    name = Column(String(80), nullable=False)
    email = Column(String(320), nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AccountSession(Base):
    __tablename__ = "account_sessions"

    token = Column(String, primary_key=True)
    account_id = Column(String, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
