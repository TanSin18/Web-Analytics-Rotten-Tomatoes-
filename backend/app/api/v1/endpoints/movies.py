"""
Movie endpoints
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, and_
from loguru import logger

from app.db.session import get_db
from app.models.movie import Movie, Review
from app.schemas.movie import (
    MovieResponse,
    MovieDetailResponse,
    MovieCreate,
    MovieUpdate,
    MovieSearchParams,
    ReviewResponse
)
from app.core.cache import cache_manager

router = APIRouter()


@router.get("/", response_model=List[MovieResponse])
async def get_movies(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    title: Optional[str] = None,
    year: Optional[int] = None,
    min_score: Optional[int] = Query(None, ge=0, le=100),
    sort_by: str = Query("updated_at", regex="^(title|year|tomatometer_score|audience_score|updated_at)$"),
    db: AsyncSession = Depends(get_db)
):
    """Get list of movies with optional filters"""

    # Check cache
    cache_key = cache_manager.cache_key("movies", skip, limit, title, year, min_score, sort_by)
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    try:
        # Build query
        query = select(Movie)

        # Apply filters
        if title:
            query = query.where(Movie.title.ilike(f"%{title}%"))
        if year:
            query = query.where(Movie.year == year)
        if min_score:
            query = query.where(
                or_(
                    Movie.tomatometer_score >= min_score,
                    Movie.audience_score >= min_score
                )
            )

        # Apply sorting
        order_column = getattr(Movie, sort_by)
        query = query.order_by(order_column.desc())

        # Apply pagination
        query = query.offset(skip).limit(limit)

        # Execute
        result = await db.execute(query)
        movies = result.scalars().all()

        # Cache result
        await cache_manager.set(cache_key, [MovieResponse.model_validate(m) for m in movies], ttl=300)

        return movies

    except Exception as e:
        logger.error(f"Failed to get movies: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve movies")


@router.get("/{movie_id}", response_model=MovieDetailResponse)
async def get_movie(movie_id: int, db: AsyncSession = Depends(get_db)):
    """Get movie details by ID"""

    # Check cache
    cache_key = cache_manager.cache_key("movie", movie_id)
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    try:
        query = select(Movie).where(Movie.id == movie_id)
        result = await db.execute(query)
        movie = result.scalar_one_or_none()

        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")

        # Cache result
        movie_data = MovieDetailResponse.model_validate(movie)
        await cache_manager.set(cache_key, movie_data, ttl=600)

        return movie_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get movie {movie_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve movie")


@router.get("/slug/{rt_id}", response_model=MovieDetailResponse)
async def get_movie_by_slug(rt_id: str, db: AsyncSession = Depends(get_db)):
    """Get movie details by Rotten Tomatoes ID"""

    # Check cache
    cache_key = cache_manager.cache_key("movie", "slug", rt_id)
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    try:
        query = select(Movie).where(Movie.rt_id == rt_id)
        result = await db.execute(query)
        movie = result.scalar_one_or_none()

        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")

        # Cache result
        movie_data = MovieDetailResponse.model_validate(movie)
        await cache_manager.set(cache_key, movie_data, ttl=600)

        return movie_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get movie {rt_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve movie")


@router.post("/", response_model=MovieResponse)
async def create_movie(movie: MovieCreate, db: AsyncSession = Depends(get_db)):
    """Create a new movie"""

    try:
        # Check if movie already exists
        query = select(Movie).where(Movie.rt_id == movie.rt_id)
        result = await db.execute(query)
        existing = result.scalar_one_or_none()

        if existing:
            raise HTTPException(status_code=400, detail="Movie already exists")

        # Create movie
        db_movie = Movie(**movie.model_dump())
        db.add(db_movie)
        await db.commit()
        await db.refresh(db_movie)

        logger.info(f"Created movie: {db_movie.title} (ID: {db_movie.id})")

        return MovieResponse.model_validate(db_movie)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create movie: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="Failed to create movie")


@router.patch("/{movie_id}", response_model=MovieResponse)
async def update_movie(
    movie_id: int,
    movie_update: MovieUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a movie"""

    try:
        # Get existing movie
        query = select(Movie).where(Movie.id == movie_id)
        result = await db.execute(query)
        movie = result.scalar_one_or_none()

        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")

        # Update fields
        update_data = movie_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(movie, field, value)

        await db.commit()
        await db.refresh(movie)

        # Clear cache
        await cache_manager.delete(cache_manager.cache_key("movie", movie_id))

        logger.info(f"Updated movie: {movie.title} (ID: {movie.id})")

        return MovieResponse.model_validate(movie)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update movie {movie_id}: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="Failed to update movie")


@router.delete("/{movie_id}")
async def delete_movie(movie_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a movie"""

    try:
        query = select(Movie).where(Movie.id == movie_id)
        result = await db.execute(query)
        movie = result.scalar_one_or_none()

        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")

        await db.delete(movie)
        await db.commit()

        # Clear cache
        await cache_manager.delete(cache_manager.cache_key("movie", movie_id))

        logger.info(f"Deleted movie: {movie.title} (ID: {movie_id})")

        return {"message": "Movie deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete movie {movie_id}: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="Failed to delete movie")


@router.get("/{movie_id}/reviews", response_model=List[ReviewResponse])
async def get_movie_reviews(
    movie_id: int,
    review_type: Optional[str] = Query(None, regex="^(critic|audience)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db)
):
    """Get reviews for a movie"""

    try:
        # Build query
        query = select(Review).where(Review.movie_id == movie_id)

        if review_type:
            query = query.where(Review.review_type == review_type)

        query = query.order_by(Review.created_at.desc()).offset(skip).limit(limit)

        # Execute
        result = await db.execute(query)
        reviews = result.scalars().all()

        return [ReviewResponse.model_validate(r) for r in reviews]

    except Exception as e:
        logger.error(f"Failed to get reviews for movie {movie_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve reviews")


@router.get("/top/rated", response_model=List[MovieResponse])
async def get_top_movies(
    metric: str = Query("tomatometer_score", regex="^(tomatometer_score|audience_score)$"),
    limit: int = Query(20, ge=1, le=100),
    min_reviews: int = Query(50, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """Get top-rated movies"""

    # Check cache
    cache_key = cache_manager.cache_key("top_movies", metric, limit, min_reviews)
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    try:
        # Build query based on metric
        if metric == "tomatometer_score":
            query = select(Movie).where(
                and_(
                    Movie.tomatometer_score.isnot(None),
                    Movie.tomatometer_count >= min_reviews
                )
            ).order_by(Movie.tomatometer_score.desc())
        else:
            query = select(Movie).where(
                and_(
                    Movie.audience_score.isnot(None),
                    Movie.audience_count >= min_reviews
                )
            ).order_by(Movie.audience_score.desc())

        query = query.limit(limit)

        # Execute
        result = await db.execute(query)
        movies = result.scalars().all()

        # Cache result
        movie_list = [MovieResponse.model_validate(m) for m in movies]
        await cache_manager.set(cache_key, movie_list, ttl=1800)

        return movie_list

    except Exception as e:
        logger.error(f"Failed to get top movies: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve top movies")
