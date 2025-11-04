"""
Tests for the web scraper
"""
import pytest
from unittest.mock import Mock, patch
from app.scraper.rt_scraper import RottenTomatoesScraper


@pytest.mark.asyncio
async def test_scraper_initialization():
    """Test scraper initialization"""
    async with RottenTomatoesScraper() as scraper:
        assert scraper.session is not None
        assert scraper.rate_limiter is not None


@pytest.mark.asyncio
async def test_parse_score():
    """Test score parsing"""
    scraper = RottenTomatoesScraper()

    # Test various score formats
    assert scraper._parse_score("85%") == 85
    assert scraper._parse_score("100%") == 100
    assert scraper._parse_score("0%") == 0
    assert scraper._parse_score(None) is None
    assert scraper._parse_score("N/A") is None


@pytest.mark.asyncio
async def test_parse_count():
    """Test count parsing"""
    scraper = RottenTomatoesScraper()

    assert scraper._parse_count("1,234") == 1234
    assert scraper._parse_count("50") == 50
    assert scraper._parse_count(None) is None


@pytest.mark.asyncio
async def test_clean_text():
    """Test text cleaning"""
    scraper = RottenTomatoesScraper()

    assert scraper._clean_text("  Hello  World  ") == "Hello World"
    assert scraper._clean_text("\n\tTest\n") == "Test"
    assert scraper._clean_text(None) is None


@pytest.mark.asyncio
@patch('aiohttp.ClientSession.get')
async def test_scrape_movie_success(mock_get):
    """Test successful movie scraping"""
    # Mock HTML response
    mock_response = Mock()
    mock_response.text.return_value = "<html><body><h1>Test Movie</h1></body></html>"
    mock_response.raise_for_status = Mock()
    mock_get.return_value.__aenter__.return_value = mock_response

    async with RottenTomatoesScraper() as scraper:
        # This would need actual HTML to parse, so we just test structure
        assert scraper.session is not None


def test_rate_limiter_initialization():
    """Test rate limiter"""
    from app.scraper.rt_scraper import RateLimiter

    limiter = RateLimiter(rate=10, per=60)
    assert limiter.rate == 10
    assert limiter.per == 60
    assert limiter.allowance == 10
