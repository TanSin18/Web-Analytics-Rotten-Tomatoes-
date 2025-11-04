"""
Pydantic schemas for movies
"""
from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, Field, HttpUrl


class MovieBase(BaseModel):
    """Base movie schema"""
    title: str = Field(..., min_length=1, max_length=500)
    year: Optional[int] = Field(None, ge=1888, le=2100)
    rating: Optional[str] = None
    synopsis: Optional[str] = None
    genres: Optional[Dict] = None
    director: Optional[str] = None
    cast: Optional[Dict] = None
    runtime: Optional[int] = Field(None, ge=0)


class MovieCreate(MovieBase):
    """Schema for creating a movie"""
    rt_id: str = Field(..., min_length=1)
    rt_url: Optional[str] = None
    poster_url: Optional[str] = None
    release_date: Optional[datetime] = None


class MovieUpdate(BaseModel):
    """Schema for updating a movie"""
    title: Optional[str] = None
    tomatometer_score: Optional[int] = Field(None, ge=0, le=100)
    audience_score: Optional[int] = Field(None, ge=0, le=100)
    tomatometer_count: Optional[int] = Field(None, ge=0)
    audience_count: Optional[int] = Field(None, ge=0)
    synopsis: Optional[str] = None
    predicted_score: Optional[float] = None
    sentiment_score: Optional[float] = None


class MovieResponse(MovieBase):
    """Schema for movie response"""
    id: int
    rt_id: str
    tomatometer_score: Optional[int] = None
    audience_score: Optional[int] = None
    tomatometer_count: Optional[int] = None
    audience_count: Optional[int] = None
    poster_url: Optional[str] = None
    rt_url: Optional[str] = None
    release_date: Optional[datetime] = None
    predicted_score: Optional[float] = None
    sentiment_score: Optional[float] = None
    scraped_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MovieDetailResponse(MovieResponse):
    """Detailed movie response with relationships"""
    reviews: List["ReviewResponse"] = []

    model_config = {"from_attributes": True}


class ReviewBase(BaseModel):
    """Base review schema"""
    author: Optional[str] = None
    content: str = Field(..., min_length=1)
    rating: Optional[float] = Field(None, ge=0, le=10)
    review_type: str = Field(..., pattern="^(critic|audience)$")
    publication: Optional[str] = None
    source_url: Optional[str] = None


class ReviewCreate(ReviewBase):
    """Schema for creating a review"""
    movie_id: int
    review_date: Optional[datetime] = None


class ReviewResponse(ReviewBase):
    """Schema for review response"""
    id: int
    movie_id: int
    sentiment_score: Optional[float] = None
    sentiment_label: Optional[str] = None
    review_date: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MovieAnalyticsResponse(BaseModel):
    """Schema for analytics response"""
    id: int
    movie_id: int
    date: datetime
    tomatometer_score: Optional[int] = None
    audience_score: Optional[int] = None
    review_count: int
    score_change: Optional[float] = None
    velocity: Optional[float] = None
    predicted_final_score: Optional[float] = None
    confidence: Optional[float] = None

    model_config = {"from_attributes": True}


class MovieSearchParams(BaseModel):
    """Search parameters for movies"""
    query: Optional[str] = None
    year: Optional[int] = None
    genre: Optional[str] = None
    min_score: Optional[int] = Field(None, ge=0, le=100)
    max_score: Optional[int] = Field(None, ge=0, le=100)
    sort_by: str = Field("updated_at", pattern="^(title|year|tomatometer_score|audience_score|updated_at)$")
    sort_order: str = Field("desc", pattern="^(asc|desc)$")
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)


class ScrapingJobResponse(BaseModel):
    """Schema for scraping job response"""
    id: int
    job_type: str
    status: str
    target_url: Optional[str] = None
    items_scraped: int
    items_failed: int
    error_message: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
