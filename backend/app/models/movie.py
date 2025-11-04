"""
Movie database models
"""
from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Integer, Float, DateTime, Text, JSON, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Movie(Base):
    """Movie model"""

    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    rt_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    year: Mapped[Optional[int]] = mapped_column(Integer, index=True)
    rating: Mapped[Optional[str]] = mapped_column(String(50))

    # Scores
    tomatometer_score: Mapped[Optional[int]] = mapped_column(Integer)
    tomatometer_count: Mapped[Optional[int]] = mapped_column(Integer)
    audience_score: Mapped[Optional[int]] = mapped_column(Integer)
    audience_count: Mapped[Optional[int]] = mapped_column(Integer)

    # Details
    synopsis: Mapped[Optional[str]] = mapped_column(Text)
    genres: Mapped[Optional[dict]] = mapped_column(JSON)
    director: Mapped[Optional[str]] = mapped_column(String(255))
    cast: Mapped[Optional[dict]] = mapped_column(JSON)

    # Metadata
    poster_url: Mapped[Optional[str]] = mapped_column(String(1000))
    release_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    runtime: Mapped[Optional[int]] = mapped_column(Integer)  # minutes

    # URLs
    rt_url: Mapped[Optional[str]] = mapped_column(String(1000))

    # Analytics
    predicted_score: Mapped[Optional[float]] = mapped_column(Float)
    sentiment_score: Mapped[Optional[float]] = mapped_column(Float)

    # Timestamps
    scraped_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    # Relationships
    reviews: Mapped[List["Review"]] = relationship("Review", back_populates="movie", cascade="all, delete-orphan")
    analytics: Mapped[List["MovieAnalytics"]] = relationship("MovieAnalytics", back_populates="movie", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("idx_movie_scores", "tomatometer_score", "audience_score"),
        Index("idx_movie_year_genre", "year"),
    )

    def __repr__(self):
        return f"<Movie(id={self.id}, title='{self.title}', year={self.year})>"


class Review(Base):
    """Review model"""

    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey("movies.id"), nullable=False, index=True)

    # Review data
    author: Mapped[Optional[str]] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    rating: Mapped[Optional[float]] = mapped_column(Float)
    review_type: Mapped[str] = mapped_column(String(50), index=True)  # 'critic' or 'audience'

    # Sentiment analysis
    sentiment_score: Mapped[Optional[float]] = mapped_column(Float)
    sentiment_label: Mapped[Optional[str]] = mapped_column(String(50))

    # Source
    source_url: Mapped[Optional[str]] = mapped_column(String(1000))
    publication: Mapped[Optional[str]] = mapped_column(String(255))

    # Timestamps
    review_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    movie: Mapped["Movie"] = relationship("Movie", back_populates="reviews")

    # Indexes
    __table_args__ = (
        Index("idx_review_movie_type", "movie_id", "review_type"),
    )

    def __repr__(self):
        return f"<Review(id={self.id}, movie_id={self.movie_id}, type='{self.review_type}')>"


class MovieAnalytics(Base):
    """Movie analytics and metrics over time"""

    __tablename__ = "movie_analytics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    movie_id: Mapped[int] = mapped_column(Integer, ForeignKey("movies.id"), nullable=False, index=True)

    # Time series data
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    # Metrics
    tomatometer_score: Mapped[Optional[int]] = mapped_column(Integer)
    audience_score: Mapped[Optional[int]] = mapped_column(Integer)
    review_count: Mapped[int] = mapped_column(Integer, default=0)

    # Trends
    score_change: Mapped[Optional[float]] = mapped_column(Float)
    velocity: Mapped[Optional[float]] = mapped_column(Float)  # rate of change

    # Predictions
    predicted_final_score: Mapped[Optional[float]] = mapped_column(Float)
    confidence: Mapped[Optional[float]] = mapped_column(Float)

    # Relationships
    movie: Mapped["Movie"] = relationship("Movie", back_populates="analytics")

    # Indexes
    __table_args__ = (
        Index("idx_analytics_movie_date", "movie_id", "date"),
    )

    def __repr__(self):
        return f"<MovieAnalytics(movie_id={self.movie_id}, date={self.date})>"


class ScrapingJob(Base):
    """Track scraping jobs"""

    __tablename__ = "scraping_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    job_type: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # Details
    target_url: Mapped[Optional[str]] = mapped_column(String(1000))
    items_scraped: Mapped[int] = mapped_column(Integer, default=0)
    items_failed: Mapped[int] = mapped_column(Integer, default=0)

    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(Text)

    # Timestamps
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Indexes
    __table_args__ = (
        Index("idx_job_status_date", "status", "started_at"),
    )

    def __repr__(self):
        return f"<ScrapingJob(id={self.id}, type='{self.job_type}', status='{self.status}')>"
