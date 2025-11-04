"""
Machine Learning endpoints
"""
from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.db.session import get_db
from app.models.movie import Movie
from app.ml.sentiment_analyzer import sentiment_analyzer
from app.ml.rating_predictor import rating_predictor

router = APIRouter()


class SentimentRequest(BaseModel):
    """Request model for sentiment analysis"""
    text: str


class SentimentBatchRequest(BaseModel):
    """Request model for batch sentiment analysis"""
    texts: List[str]


class PredictionRequest(BaseModel):
    """Request model for rating prediction"""
    movie_id: int


@router.post("/sentiment/analyze")
async def analyze_sentiment(request: SentimentRequest) -> Dict[str, Any]:
    """Analyze sentiment of text"""

    try:
        result = sentiment_analyzer.analyze(request.text)
        return {
            "text": request.text[:100] + "..." if len(request.text) > 100 else request.text,
            "sentiment": result
        }

    except Exception as e:
        logger.error(f"Sentiment analysis failed: {e}")
        raise HTTPException(status_code=500, detail="Sentiment analysis failed")


@router.post("/sentiment/batch")
async def analyze_sentiment_batch(request: SentimentBatchRequest) -> Dict[str, Any]:
    """Analyze sentiment of multiple texts"""

    try:
        results = sentiment_analyzer.analyze_batch(request.texts)

        # Aggregate results
        aggregated = sentiment_analyzer.aggregate_sentiments(results)

        return {
            "total_texts": len(request.texts),
            "individual_results": results,
            "aggregated": aggregated
        }

    except Exception as e:
        logger.error(f"Batch sentiment analysis failed: {e}")
        raise HTTPException(status_code=500, detail="Batch sentiment analysis failed")


@router.post("/predict/rating")
async def predict_rating(
    request: PredictionRequest,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Predict movie rating"""

    try:
        # Get movie data
        query = select(Movie).where(Movie.id == request.movie_id)
        result = await db.execute(query)
        movie = result.scalar_one_or_none()

        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")

        # Prepare movie data
        movie_data = {
            "tomatometer_score": movie.tomatometer_score,
            "audience_score": movie.audience_score,
            "review_count": movie.tomatometer_count or 0,
            "release_date": movie.release_date,
            "sentiment_score": movie.sentiment_score,
            "genres": movie.genres,
            "director": movie.director,
            "cast": movie.cast
        }

        # Make prediction
        prediction = rating_predictor.predict(movie_data)

        # Update movie with prediction
        movie.predicted_score = prediction['predicted_score']
        await db.commit()

        return {
            "movie_id": movie.id,
            "title": movie.title,
            "current_score": movie.tomatometer_score,
            "prediction": prediction
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Rating prediction failed: {e}")
        raise HTTPException(status_code=500, detail="Rating prediction failed")


@router.get("/model/info")
async def get_model_info() -> Dict[str, Any]:
    """Get information about loaded ML models"""

    return {
        "sentiment_analyzer": {
            "model": sentiment_analyzer.model_name,
            "initialized": sentiment_analyzer.initialized,
            "device": sentiment_analyzer.device
        },
        "rating_predictor": {
            "model_type": "GradientBoostingRegressor",
            "features": rating_predictor.feature_names,
            "initialized": rating_predictor.model is not None
        }
    }


@router.post("/train/predictor")
async def train_predictor(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Train rating prediction model on available data"""

    try:
        # Get all movies with sufficient data
        query = select(Movie).where(
            Movie.tomatometer_score.isnot(None),
            Movie.audience_score.isnot(None)
        )
        result = await db.execute(query)
        movies = result.scalars().all()

        if len(movies) < 10:
            raise HTTPException(
                status_code=400,
                detail="Insufficient training data (need at least 10 movies)"
            )

        # Prepare training data
        training_data = []
        for movie in movies:
            movie_data = {
                "tomatometer_score": movie.tomatometer_score,
                "audience_score": movie.audience_score,
                "review_count": movie.tomatometer_count or 0,
                "release_date": movie.release_date,
                "sentiment_score": movie.sentiment_score or 0.0,
                "genres": movie.genres,
                "director": movie.director,
                "cast": movie.cast,
                "final_rating": movie.tomatometer_score  # Target
            }
            training_data.append(movie_data)

        # Train model
        metrics = rating_predictor.train(training_data)

        logger.info(f"Model trained on {len(training_data)} samples")

        return {
            "status": "success",
            "training_samples": len(training_data),
            "metrics": metrics
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Model training failed: {e}")
        raise HTTPException(status_code=500, detail="Model training failed")
