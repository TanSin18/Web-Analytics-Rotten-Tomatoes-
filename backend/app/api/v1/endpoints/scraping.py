"""
Scraping endpoints
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from loguru import logger

from app.db.session import get_db
from app.models.movie import Movie, Review, ScrapingJob
from app.schemas.movie import ScrapingJobResponse
from app.scraper.rt_scraper import RottenTomatoesScraper
from app.ml.sentiment_analyzer import sentiment_analyzer

router = APIRouter()


async def scrape_movie_task(movie_slug: str, db: AsyncSession):
    """Background task to scrape a movie"""
    job = ScrapingJob(
        job_type="movie",
        status="running",
        target_url=f"https://www.rottentomatoes.com/m/{movie_slug}"
    )
    db.add(job)
    await db.commit()

    try:
        async with RottenTomatoesScraper() as scraper:
            # Scrape movie data
            movie_data = await scraper.scrape_movie(movie_slug)

            # Check if movie exists
            query = select(Movie).where(Movie.rt_id == movie_slug)
            result = await db.execute(query)
            existing_movie = result.scalar_one_or_none()

            if existing_movie:
                # Update existing movie
                for key, value in movie_data.items():
                    if value is not None:
                        setattr(existing_movie, key, value)
                movie = existing_movie
            else:
                # Create new movie
                movie = Movie(**movie_data)
                db.add(movie)

            await db.commit()
            await db.refresh(movie)

            # Scrape reviews
            reviews_data = await scraper.scrape_reviews(movie_slug, limit=100)

            # Process and save reviews
            for review_data in reviews_data:
                review_data['movie_id'] = movie.id

                # Analyze sentiment
                sentiment = sentiment_analyzer.analyze(review_data['content'])
                review_data['sentiment_score'] = sentiment.get('sentiment_score')
                review_data['sentiment_label'] = sentiment.get('label')

                review = Review(**review_data)
                db.add(review)

            await db.commit()

            # Update job status
            job.status = "completed"
            job.items_scraped = 1 + len(reviews_data)
            job.completed_at = datetime.utcnow()
            await db.commit()

            logger.info(f"Successfully scraped movie: {movie_slug}")

    except Exception as e:
        logger.error(f"Failed to scrape movie {movie_slug}: {e}")
        job.status = "failed"
        job.error_message = str(e)
        job.completed_at = datetime.utcnow()
        await db.commit()


@router.post("/movie/{movie_slug}", response_model=ScrapingJobResponse)
async def scrape_movie(
    movie_slug: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Trigger movie scraping job"""

    # Create job
    job = ScrapingJob(
        job_type="movie",
        status="pending",
        target_url=f"https://www.rottentomatoes.com/m/{movie_slug}"
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Add background task
    background_tasks.add_task(scrape_movie_task, movie_slug, db)

    logger.info(f"Scheduled scraping job for movie: {movie_slug}")

    return ScrapingJobResponse.model_validate(job)


@router.post("/search/{query}")
async def search_and_scrape(
    query: str,
    limit: int = 10,
    background_tasks: BackgroundTasks = None,
    db: AsyncSession = Depends(get_db)
):
    """Search for movies and optionally scrape them"""

    try:
        async with RottenTomatoesScraper() as scraper:
            results = await scraper.search_movies(query, limit=limit)

            # Save basic movie info
            movies_created = []
            for result in results:
                # Check if movie exists
                query_db = select(Movie).where(Movie.rt_id == result['rt_id'])
                db_result = await db.execute(query_db)
                existing = db_result.scalar_one_or_none()

                if not existing:
                    movie = Movie(**result)
                    db.add(movie)
                    movies_created.append(result['rt_id'])

            await db.commit()

            return {
                "query": query,
                "results_found": len(results),
                "movies_created": len(movies_created),
                "results": results
            }

    except Exception as e:
        logger.error(f"Search and scrape failed: {e}")
        raise HTTPException(status_code=500, detail="Search failed")


@router.get("/jobs", response_model=List[ScrapingJobResponse])
async def get_scraping_jobs(
    status: str = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    """Get scraping jobs"""

    try:
        query = select(ScrapingJob)

        if status:
            query = query.where(ScrapingJob.status == status)

        query = query.order_by(ScrapingJob.started_at.desc()).limit(limit)

        result = await db.execute(query)
        jobs = result.scalars().all()

        return [ScrapingJobResponse.model_validate(j) for j in jobs]

    except Exception as e:
        logger.error(f"Failed to get scraping jobs: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve jobs")


@router.get("/jobs/{job_id}", response_model=ScrapingJobResponse)
async def get_scraping_job(job_id: int, db: AsyncSession = Depends(get_db)):
    """Get scraping job by ID"""

    try:
        query = select(ScrapingJob).where(ScrapingJob.id == job_id)
        result = await db.execute(query)
        job = result.scalar_one_or_none()

        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        return ScrapingJobResponse.model_validate(job)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve job")
