"""
Rotten Tomatoes web scraper with async support and rate limiting
"""
import asyncio
import re
from typing import Dict, List, Optional, Any
from datetime import datetime
from urllib.parse import urljoin

import aiohttp
from bs4 import BeautifulSoup
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings


class RateLimiter:
    """Simple token bucket rate limiter"""

    def __init__(self, rate: int, per: int = 60):
        self.rate = rate
        self.per = per
        self.allowance = rate
        self.last_check = asyncio.get_event_loop().time()

    async def acquire(self):
        """Acquire permission to make a request"""
        current = asyncio.get_event_loop().time()
        time_passed = current - self.last_check
        self.last_check = current
        self.allowance += time_passed * (self.rate / self.per)

        if self.allowance > self.rate:
            self.allowance = self.rate

        if self.allowance < 1.0:
            sleep_time = (1.0 - self.allowance) * (self.per / self.rate)
            await asyncio.sleep(sleep_time)
            self.allowance = 0.0
        else:
            self.allowance -= 1.0


class RottenTomatoesScraper:
    """Async Rotten Tomatoes scraper"""

    BASE_URL = "https://www.rottentomatoes.com"

    def __init__(self):
        self.rate_limiter = RateLimiter(settings.SCRAPER_RATE_LIMIT)
        self.session: Optional[aiohttp.ClientSession] = None
        self.semaphore = asyncio.Semaphore(settings.SCRAPER_CONCURRENT_REQUESTS)

    async def __aenter__(self):
        """Async context manager entry"""
        headers = {
            "User-Agent": settings.SCRAPER_USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }

        timeout = aiohttp.ClientTimeout(total=settings.SCRAPER_REQUEST_TIMEOUT)
        self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()

    @retry(
        stop=stop_after_attempt(settings.SCRAPER_MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def _fetch(self, url: str) -> str:
        """Fetch URL content with rate limiting and retries"""
        await self.rate_limiter.acquire()

        async with self.semaphore:
            logger.debug(f"Fetching: {url}")
            async with self.session.get(url) as response:
                response.raise_for_status()
                return await response.text()

    def _parse_score(self, text: Optional[str]) -> Optional[int]:
        """Parse score from text"""
        if not text:
            return None

        match = re.search(r'(\d+)%', text)
        if match:
            return int(match.group(1))

        try:
            return int(re.sub(r'\D', '', text))
        except ValueError:
            return None

    def _parse_count(self, text: Optional[str]) -> Optional[int]:
        """Parse review count from text"""
        if not text:
            return None

        # Remove commas and extract number
        match = re.search(r'([\d,]+)', text)
        if match:
            return int(match.group(1).replace(',', ''))
        return None

    def _clean_text(self, text: Optional[str]) -> Optional[str]:
        """Clean and normalize text"""
        if not text:
            return None
        return ' '.join(text.strip().split())

    async def scrape_movie(self, movie_slug: str) -> Dict[str, Any]:
        """
        Scrape movie details from Rotten Tomatoes

        Args:
            movie_slug: Movie identifier slug (e.g., 'the_matrix')

        Returns:
            Dictionary with movie data
        """
        url = f"{self.BASE_URL}/m/{movie_slug}"

        try:
            html = await self._fetch(url)
            soup = BeautifulSoup(html, 'lxml')

            movie_data = {
                "rt_id": movie_slug,
                "rt_url": url,
                "title": self._extract_title(soup),
                "year": self._extract_year(soup),
                "rating": self._extract_rating(soup),
                "tomatometer_score": self._extract_tomatometer_score(soup),
                "tomatometer_count": self._extract_tomatometer_count(soup),
                "audience_score": self._extract_audience_score(soup),
                "audience_count": self._extract_audience_count(soup),
                "synopsis": self._extract_synopsis(soup),
                "genres": self._extract_genres(soup),
                "director": self._extract_director(soup),
                "cast": self._extract_cast(soup),
                "poster_url": self._extract_poster(soup),
                "release_date": self._extract_release_date(soup),
                "runtime": self._extract_runtime(soup),
            }

            logger.info(f"Successfully scraped movie: {movie_data['title']}")
            return movie_data

        except Exception as e:
            logger.error(f"Failed to scrape movie {movie_slug}: {e}")
            raise

    def _extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract movie title"""
        title_elem = soup.select_one('h1[data-qa="score-panel-movie-title"]')
        if not title_elem:
            title_elem = soup.select_one('h1.title')
        return self._clean_text(title_elem.text) if title_elem else None

    def _extract_year(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract release year"""
        year_elem = soup.select_one('[data-qa="score-panel-year"]')
        if not year_elem:
            year_elem = soup.select_one('.year')

        if year_elem:
            match = re.search(r'(\d{4})', year_elem.text)
            if match:
                return int(match.group(1))
        return None

    def _extract_rating(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract movie rating (G, PG, PG-13, R, etc.)"""
        rating_elem = soup.select_one('[data-qa="score-panel-rating"]')
        return self._clean_text(rating_elem.text) if rating_elem else None

    def _extract_tomatometer_score(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract Tomatometer score"""
        score_elem = soup.select_one('[data-qa="tomatometer-score"]')
        if not score_elem:
            score_elem = soup.select_one('.tomatometer-score')
        return self._parse_score(score_elem.text) if score_elem else None

    def _extract_tomatometer_count(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract Tomatometer review count"""
        count_elem = soup.select_one('[data-qa="tomatometer-count"]')
        return self._parse_count(count_elem.text) if count_elem else None

    def _extract_audience_score(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract audience score"""
        score_elem = soup.select_one('[data-qa="audience-score"]')
        if not score_elem:
            score_elem = soup.select_one('.audience-score')
        return self._parse_score(score_elem.text) if score_elem else None

    def _extract_audience_count(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract audience review count"""
        count_elem = soup.select_one('[data-qa="audience-count"]')
        return self._parse_count(count_elem.text) if count_elem else None

    def _extract_synopsis(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract movie synopsis"""
        synopsis_elem = soup.select_one('[data-qa="movie-info-synopsis"]')
        if not synopsis_elem:
            synopsis_elem = soup.select_one('#movieSynopsis')
        return self._clean_text(synopsis_elem.text) if synopsis_elem else None

    def _extract_genres(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Extract genres"""
        genre_elems = soup.select('[data-qa="movie-info-item-value"] a')
        if genre_elems:
            return {"genres": [self._clean_text(g.text) for g in genre_elems]}
        return None

    def _extract_director(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract director"""
        director_elem = soup.select_one('[data-qa="movie-info-director"]')
        return self._clean_text(director_elem.text) if director_elem else None

    def _extract_cast(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Extract cast members"""
        cast_elems = soup.select('[data-qa="cast-crew-item"]')
        if cast_elems:
            cast_list = [self._clean_text(c.text) for c in cast_elems[:10]]  # Top 10
            return {"cast": cast_list}
        return None

    def _extract_poster(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract poster image URL"""
        poster_elem = soup.select_one('img[data-qa="poster-image"]')
        if not poster_elem:
            poster_elem = soup.select_one('.posterImage')

        if poster_elem and poster_elem.get('src'):
            return poster_elem['src']
        return None

    def _extract_release_date(self, soup: BeautifulSoup) -> Optional[datetime]:
        """Extract release date"""
        date_elem = soup.select_one('[data-qa="movie-info-item-label"]:contains("Release Date") + [data-qa="movie-info-item-value"]')
        if date_elem:
            try:
                date_text = self._clean_text(date_elem.text)
                # Parse date (format may vary)
                from dateutil import parser
                return parser.parse(date_text)
            except:
                pass
        return None

    def _extract_runtime(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract runtime in minutes"""
        runtime_elem = soup.select_one('[data-qa="movie-info-runtime"]')
        if runtime_elem:
            match = re.search(r'(\d+)h?\s*(\d+)?m?', runtime_elem.text)
            if match:
                hours = int(match.group(1)) if match.group(1) else 0
                minutes = int(match.group(2)) if match.group(2) else 0
                return hours * 60 + minutes
        return None

    async def scrape_reviews(self, movie_slug: str, review_type: str = "all", limit: int = 50) -> List[Dict[str, Any]]:
        """
        Scrape reviews for a movie

        Args:
            movie_slug: Movie identifier
            review_type: 'critic', 'audience', or 'all'
            limit: Maximum number of reviews to scrape

        Returns:
            List of review dictionaries
        """
        reviews = []

        if review_type in ["critic", "all"]:
            critic_reviews = await self._scrape_critic_reviews(movie_slug, limit)
            reviews.extend(critic_reviews)

        if review_type in ["audience", "all"]:
            audience_reviews = await self._scrape_audience_reviews(movie_slug, limit)
            reviews.extend(audience_reviews)

        logger.info(f"Scraped {len(reviews)} reviews for {movie_slug}")
        return reviews[:limit]

    async def _scrape_critic_reviews(self, movie_slug: str, limit: int) -> List[Dict[str, Any]]:
        """Scrape critic reviews"""
        url = f"{self.BASE_URL}/m/{movie_slug}/reviews"
        reviews = []

        try:
            html = await self._fetch(url)
            soup = BeautifulSoup(html, 'lxml')

            review_elems = soup.select('.review_table_row')[:limit]

            for elem in review_elems:
                review_data = {
                    "review_type": "critic",
                    "author": self._clean_text(elem.select_one('.critic_name')?.text),
                    "publication": self._clean_text(elem.select_one('.publication')?.text),
                    "content": self._clean_text(elem.select_one('.review_desc')?.text),
                    "source_url": elem.select_one('a.article_link')?.get('href'),
                }
                reviews.append(review_data)

        except Exception as e:
            logger.error(f"Failed to scrape critic reviews: {e}")

        return reviews

    async def _scrape_audience_reviews(self, movie_slug: str, limit: int) -> List[Dict[str, Any]]:
        """Scrape audience reviews"""
        url = f"{self.BASE_URL}/m/{movie_slug}/reviews?type=user"
        reviews = []

        try:
            html = await self._fetch(url)
            soup = BeautifulSoup(html, 'lxml')

            review_elems = soup.select('.audience-review')[:limit]

            for elem in review_elems:
                rating_elem = elem.select_one('.rating')
                rating = None
                if rating_elem:
                    rating_match = re.search(r'([\d.]+)', rating_elem.text)
                    if rating_match:
                        rating = float(rating_match.group(1))

                review_data = {
                    "review_type": "audience",
                    "author": self._clean_text(elem.select_one('.audience-review-author')?.text),
                    "content": self._clean_text(elem.select_one('.audience-review-text')?.text),
                    "rating": rating,
                }
                reviews.append(review_data)

        except Exception as e:
            logger.error(f"Failed to scrape audience reviews: {e}")

        return reviews

    async def search_movies(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Search for movies on Rotten Tomatoes

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            List of movie search results
        """
        url = f"{self.BASE_URL}/search?search={query}"

        try:
            html = await self._fetch(url)
            soup = BeautifulSoup(html, 'lxml')

            results = []
            search_results = soup.select('.search-page-media-row')[:limit]

            for result in search_results:
                movie_link = result.select_one('a')
                if movie_link and movie_link.get('href'):
                    slug = movie_link['href'].split('/')[-1]
                    results.append({
                        "rt_id": slug,
                        "title": self._clean_text(result.select_one('.title')?.text),
                        "year": self._extract_year(result),
                        "rt_url": urljoin(self.BASE_URL, movie_link['href'])
                    })

            logger.info(f"Found {len(results)} movies for query: {query}")
            return results

        except Exception as e:
            logger.error(f"Failed to search movies: {e}")
            return []
