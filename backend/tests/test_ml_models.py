"""
Tests for ML models
"""
import pytest
import numpy as np
from app.ml.sentiment_analyzer import SentimentAnalyzer
from app.ml.rating_predictor import RatingPredictor, TrendAnalyzer
from datetime import datetime, timedelta


def test_sentiment_analyzer_initialization():
    """Test sentiment analyzer initialization"""
    analyzer = SentimentAnalyzer()
    assert analyzer is not None


def test_sentiment_analyze_basic():
    """Test basic sentiment analysis"""
    analyzer = SentimentAnalyzer()

    # Test positive sentiment
    result = analyzer.analyze("This movie is amazing and wonderful!")
    assert 'label' in result
    assert 'score' in result
    assert 'sentiment_score' in result

    # Test negative sentiment
    result = analyzer.analyze("This movie is terrible and boring.")
    assert 'label' in result
    assert 'score' in result


def test_sentiment_batch_analysis():
    """Test batch sentiment analysis"""
    analyzer = SentimentAnalyzer()

    texts = [
        "Great movie!",
        "Terrible film.",
        "It was okay."
    ]

    results = analyzer.analyze_batch(texts)
    assert len(results) == 3
    assert all('label' in r for r in results)


def test_sentiment_aggregation():
    """Test sentiment aggregation"""
    analyzer = SentimentAnalyzer()

    sentiments = [
        {'label': 'POSITIVE', 'sentiment_score': 0.9},
        {'label': 'POSITIVE', 'sentiment_score': 0.8},
        {'label': 'NEGATIVE', 'sentiment_score': -0.7},
    ]

    aggregated = analyzer.aggregate_sentiments(sentiments)
    assert 'mean_score' in aggregated
    assert 'positive_ratio' in aggregated
    assert 'negative_ratio' in aggregated
    assert aggregated['total_reviews'] == 3


def test_rating_predictor_initialization():
    """Test rating predictor initialization"""
    predictor = RatingPredictor()
    assert predictor is not None
    assert len(predictor.feature_names) > 0


def test_rating_predictor_feature_extraction():
    """Test feature extraction"""
    predictor = RatingPredictor()

    movie_data = {
        'tomatometer_score': 85,
        'audience_score': 90,
        'review_count': 100,
        'release_date': datetime(2020, 1, 1),
        'sentiment_score': 0.8,
        'genres': {'genres': ['Action', 'Drama']},
    }

    features = predictor.extract_features(movie_data)
    assert features.shape[1] == len(predictor.feature_names)
    assert features[0, 0] == 85  # tomatometer_score
    assert features[0, 1] == 90  # audience_score


def test_rating_prediction():
    """Test rating prediction"""
    predictor = RatingPredictor()

    movie_data = {
        'tomatometer_score': 85,
        'audience_score': 90,
        'review_count': 100,
        'release_date': datetime(2020, 1, 1),
        'sentiment_score': 0.8,
        'genres': {'genres': ['Action']},
    }

    prediction = predictor.predict(movie_data)
    assert 'predicted_score' in prediction
    assert 'confidence' in prediction
    assert 0 <= prediction['predicted_score'] <= 100


def test_trend_analyzer():
    """Test trend analysis"""
    # Create sample analytics data
    base_date = datetime.utcnow()
    analytics_data = [
        {
            'date': base_date - timedelta(days=i),
            'tomatometer_score': 70 + i  # Increasing trend
        }
        for i in range(10, 0, -1)
    ]

    trend = TrendAnalyzer.analyze_trend(analytics_data)
    assert 'trend' in trend
    assert 'velocity' in trend
    assert 'acceleration' in trend
    assert trend['trend'] in ['rising', 'falling', 'stable']


def test_trend_prediction():
    """Test future score prediction"""
    base_date = datetime.utcnow()
    analytics_data = [
        {
            'date': base_date - timedelta(days=i),
            'tomatometer_score': 70 + i
        }
        for i in range(10, 0, -1)
    ]

    prediction = TrendAnalyzer.predict_future_score(analytics_data, days_ahead=7)
    assert 'predicted_score' in prediction
    assert 'confidence_low' in prediction
    assert 'confidence_high' in prediction
    assert 0 <= prediction['predicted_score'] <= 100


def test_trend_insufficient_data():
    """Test trend analysis with insufficient data"""
    analytics_data = [
        {'date': datetime.utcnow(), 'tomatometer_score': 70}
    ]

    trend = TrendAnalyzer.analyze_trend(analytics_data)
    assert trend['trend'] == 'insufficient_data'
    assert trend['velocity'] == 0.0
