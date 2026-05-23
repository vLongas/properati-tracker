"""SQLAlchemy ORM models for properati-tracker."""
from __future__ import annotations

from datetime import datetime, UTC
from typing import List, Optional

from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class Listing(Base):
    """Real estate listing scraped from a source website."""

    __tablename__ = "listings"
    __table_args__ = (UniqueConstraint("source", "source_id", name="uq_source_listing"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    source_id: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(500))
    price_usd: Mapped[Optional[float]] = mapped_column(Float)
    price_ars: Mapped[Optional[float]] = mapped_column(Float)
    m2_total: Mapped[Optional[float]] = mapped_column(Float)
    m2_covered: Mapped[Optional[float]] = mapped_column(Float)
    neighborhood: Mapped[Optional[str]] = mapped_column(String(100))
    address: Mapped[Optional[str]] = mapped_column(String(300))
    rooms: Mapped[Optional[int]] = mapped_column(Integer)
    bathrooms: Mapped[Optional[int]] = mapped_column(Integer)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    scraped_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    price_history: Mapped[List[PriceHistory]] = relationship(
        "PriceHistory", back_populates="listing", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<Listing(id={self.id}, source={self.source!r}, "
            f"neighborhood={self.neighborhood!r}, price_usd={self.price_usd})>"
        )


class PriceHistory(Base):
    """Price snapshot for a listing at a point in time."""

    __tablename__ = "price_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("listings.id"), nullable=False
    )
    price_usd: Mapped[Optional[float]] = mapped_column(Float)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))

    listing: Mapped[Listing] = relationship("Listing", back_populates="price_history")

    def __repr__(self) -> str:
        return (
            f"<PriceHistory(listing_id={self.listing_id}, "
            f"price_usd={self.price_usd}, recorded_at={self.recorded_at})>"
        )
