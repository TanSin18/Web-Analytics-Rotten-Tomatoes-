"""
Analytics endpoints
"""
from typing import List, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from loguru import logger

from app.db.session import get_db
from app.models.movie import Movie, Review, MovieAnalytics
from app.schemas.movie import MovieAnalyticsResponse
from app.ml.rating_predictor import trend_analyzer
from app.core.cache import cache_manager

router = APIRouter()


@router.get("/trends")
async def get_trends(
    days: int = Query(30, ge=1, le=365),
    metric: str = Query("tomatometer_score", regex="^(tomatometer_score|audience_score|review_count)$"),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get trending movies and overall trends"""

    # Check cache
    cache_key = cache_manager.cache_key("trends", days, metric)
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        # Get movies updated in the last N days
        query = select(Movie).where(Movie.updated_at >= cutoff_date)
        result = await db.execute(query)
        recent_movies = result.scalars().all()

        # Calculate trends
        trending_up = []
        trending_down = []

        for movie in recent_movies:
            # Get historical analytics
            analytics_query = select(MovieAnalytics).where(
                MovieAnalytics.movie_id == movie.id
            ).order_by(MovieAnalytics.date.desc()).limit(10)

            analytics_result = await db.execute(analytics_query)
            analytics = analytics_result.scalars().all()

            if len(analytics) >= 2:
                analytics_data = [
                    {
                        "date": a.date,
                        "tomatometer_score": a.tomatometer_score,
                        "audience_score": a.audience_score
                    }
                    for a in analytics
                ]

                trend = trend_analyzer.analyze_trend(analytics_data)

                if trend['velocity'] > 1.0:
                    trending_up.append({
                        "movie_id": movie.id,
                        "title": movie.title,
                        "velocity": trend['velocity'],
                        "current_score": trend['current_score']
                    })
                elif trend['velocity'] < -1.0:
                    trending_down.append({
                        "movie_id": movie.id,
                        "title": movie.title,
                        "velocity": trend['velocity'],
                        "current_score": trend['current_score']
                    })

        # Sort by velocity
        trending_up.sort(key=lambda x: x['velocity'], reverse=True)
        trending_down.sort(key=lambda x: x['velocity'])

        result_data = {
            "period_days": days,
            "metric": metric,
            "trending_up": trending_up[:10],
            "trending_down": trending_down[:10],
            "total_movies_analyzed": len(recent_movies)
        }

        # Cache result
        await cache_manager.set(cache_key, result_data, ttl=1800)

        return result_data

    except Exception as e:
        logger.error(f"Failed to get trends: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve trends")


@router.get("/movie/{movie_id}/history", response_model=List[MovieAnalyticsResponse])
async def get_movie_history(
    movie_id: int,
    days: int = Query(90, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """Get historical analytics for a movie"""

    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        query = select(MovieAnalytics).where(
            MovieAnalytics.movie_id == movie_id,
            MovieAnalytics.date >= cutoff_date
        ).order_by(MovieAnalytics.date.asc())

        result = await db.execute(query)
        analytics = result.scalars().all()

        return [MovieAnalyticsResponse.model_validate(a) for a in analytics]

    except Exception as e:
        logger.error(f"Failed to get movie history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve history")


@router.get("/movie/{movie_id}/trend")
async def analyze_movie_trend(movie_id: int, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Analyze trend for a specific movie"""

    try:
        # Get recent analytics
        query = select(MovieAnalytics).where(
            MovieAnalytics.movie_id == movie_id
        ).order_by(MovieAnalytics.date.desc()).limit(30)

        result = await db.execute(query)
        analytics = result.scalars().all()

        if not analytics:
            raise HTTPException(status_code=404, detail="No analytics data found")

        analytics_data = [
            {
                "date": a.date,
                "tomatometer_score": a.tomatometer_score,
                "audience_score": a.audience_score
            }
            for a in analytics
        ]

        # Analyze trend
        trend = trend_analyzer.analyze_trend(analytics_data)

        # Predict future scores
        predictions = []
        for days_ahead in [7, 14, 30]:
            pred = trend_analyzer.predict_future_score(analytics_data, days_ahead)
            predictions.append(pred)

        return {
            "movie_id": movie_id,
            "trend_analysis": trend,
            "predictions": predictions
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to analyze trend: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze trend")


@router.get("/statistics")
async def get_platform_statistics(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Get overall platform statistics"""

    # Check cache
    cache_key = "platform_statistics"
    cached = await cache_manager.get(cache_key)
    if cached:
        return cached

    try:
        # Total movies
        total_movies_query = select(func.count(Movie.id))
        total_movies_result = await db.execute(total_movies_query)
        total_movies = total_movies_result.scalar()

        # Total reviews
        total_reviews_query = select(func.count(Review.id))
        total_reviews_result = await db.execute(total_reviews_query)
        total_reviews = total_reviews_result.scalar()

        # Average scores
        avg_tomatometer_query = select(func.avg(Movie.tomatometer_score)).where(
            Movie.tomatometer_score.isnot(None)
        )
        avg_tomatometer_result = await db.execute(avg_tomatometer_query)
        avg_tomatometer = avg_tomatometer_result.scalar()

        avg_audience_query = select(func.avg(Movie.audience_score)).where(
            Movie.audience_score.isnot(None)
        )
        avg_audience_result = await db.execute(avg_audience_query)
        avg_audience = avg_audience_result.scalar()

        # Recent activity
        recent_cutoff = datetime.utcnow() - timedelta(days=7)
        recent_movies_query = select(func.count(Movie.id)).where(
            Movie.scraped_at >= recent_cutoff
        )
        recent_movies_result = await db.execute(recent_movies_query)
        recent_movies = recent_movies_result.scalar()

        statistics = {
            "total_movies": total_movies,
            "total_reviews": total_reviews,
            "average_tomatometer_score": round(float(avg_tomatometer or 0), 2),
            "average_audience_score": round(float(avg_audience or 0), 2),
            "movies_added_last_7_days": recent_movies,
            "last_updated": datetime.utcnow().isoformat()
        }

        # Cache for 10 minutes
        await cache_manager.set(cache_key, statistics, ttl=600)

        return statistics

    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")


@router.get("/genre/{genre}")
async def get_genre_analytics(genre: str, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Get analytics for a specific genre"""

    try:
        # Find movies with this genre
        # Note: This is a simplified query - actual implementation would need JSON querying
        query = select(Movie).where(Movie.genres.isnot(None))
        result = await db.execute(query)
        all_movies = result.scalars().all()

        # Filter movies by genre
        genre_movies = [
            m for m in all_movies
            if m.genres and genre.lower() in str(m.genres).lower()
        ]

        if not genre_movies:
            raise HTTPException(status_code=404, detail="No movies found for this genre")

        # Calculate statistics
        scores = [m.tomatometer_score for m in genre_movies if m.tomatometer_score]
        audience_scores = [m.audience_score for m in genre_movies if m.audience_score]

        import numpy as np

        return {
            "genre": genre,
            "total_movies": len(genre_movies),
            "avg_tomatometer_score": round(float(np.mean(scores)), 2) if scores else 0,
            "avg_audience_score": round(float(np.mean(audience_scores)), 2) if audience_scores else 0,
            "median_tomatometer": int(np.median(scores)) if scores else 0,
            "top_rated": sorted(
                [
                    {
                        "id": m.id,
                        "title": m.title,
                        "year": m.year,
                        "score": m.tomatometer_score
                    }
                    for m in genre_movies if m.tomatometer_score
                ],
                key=lambda x: x['score'],
                reverse=True
            )[:10]
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get genre analytics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve genre analytics")
