"""
ML models for rating prediction and trend analysis
"""
from typing import Dict, List, Optional, Tuple
import numpy as np
from datetime import datetime, timedelta
from loguru import logger

try:
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split
    import joblib
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("scikit-learn not available, predictions will be disabled")

from app.core.config import settings


class RatingPredictor:
    """ML model for predicting movie ratings"""

    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_names = [
            'tomatometer_score',
            'audience_score',
            'review_count',
            'days_since_release',
            'sentiment_score',
            'genre_encoded',
            'director_rating',
            'cast_rating'
        ]

        if SKLEARN_AVAILABLE:
            self._initialize_model()

    def _initialize_model(self):
        """Initialize the prediction model"""
        try:
            # Try to load saved model
            model_path = f"{settings.ML_MODEL_PATH}/rating_predictor.pkl"
            scaler_path = f"{settings.ML_MODEL_PATH}/rating_scaler.pkl"

            try:
                self.model = joblib.load(model_path)
                self.scaler = joblib.load(scaler_path)
                logger.info("Loaded saved rating prediction model")
            except FileNotFoundError:
                # Create new model
                self.model = GradientBoostingRegressor(
                    n_estimators=100,
                    learning_rate=0.1,
                    max_depth=5,
                    random_state=42
                )
                self.scaler = StandardScaler()
                logger.info("Initialized new rating prediction model")

        except Exception as e:
            logger.error(f"Failed to initialize model: {e}")

    def extract_features(self, movie_data: Dict) -> np.ndarray:
        """
        Extract features from movie data

        Args:
            movie_data: Dictionary with movie information

        Returns:
            Feature array
        """
        features = []

        # Numeric features
        features.append(movie_data.get('tomatometer_score', 0) or 0)
        features.append(movie_data.get('audience_score', 0) or 0)
        features.append(movie_data.get('review_count', 0) or 0)

        # Days since release
        release_date = movie_data.get('release_date')
        if isinstance(release_date, datetime):
            days = (datetime.utcnow() - release_date).days
        else:
            days = 0
        features.append(days)

        # Sentiment score
        features.append(movie_data.get('sentiment_score', 0.0) or 0.0)

        # Genre encoding (simplified)
        genres = movie_data.get('genres', {})
        genre_score = 0
        if isinstance(genres, dict) and 'genres' in genres:
            # Simple encoding based on genre popularity
            popular_genres = {'Action': 1.2, 'Comedy': 1.1, 'Drama': 1.0, 'Horror': 0.9}
            for genre in genres['genres']:
                genre_score += popular_genres.get(genre, 1.0)
        features.append(genre_score)

        # Director and cast ratings (placeholder - would need historical data)
        features.append(0.0)  # director_rating
        features.append(0.0)  # cast_rating

        return np.array(features).reshape(1, -1)

    def predict(self, movie_data: Dict) -> Dict[str, float]:
        """
        Predict movie rating

        Args:
            movie_data: Dictionary with movie information

        Returns:
            Dictionary with prediction and confidence
        """
        if not SKLEARN_AVAILABLE or self.model is None:
            logger.warning("Prediction model not available")
            return {"predicted_score": 0.0, "confidence": 0.0}

        try:
            features = self.extract_features(movie_data)

            # Scale features if scaler is fitted
            if hasattr(self.scaler, 'mean_'):
                features_scaled = self.scaler.transform(features)
            else:
                features_scaled = features

            # Make prediction
            prediction = self.model.predict(features_scaled)[0]

            # Clip to valid range
            prediction = np.clip(prediction, 0, 100)

            # Calculate confidence (simplified)
            confidence = 0.8  # Placeholder

            return {
                "predicted_score": float(prediction),
                "confidence": float(confidence)
            }

        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return {"predicted_score": 0.0, "confidence": 0.0}

    def train(self, training_data: List[Dict]) -> Dict[str, float]:
        """
        Train the model on historical data

        Args:
            training_data: List of movie dictionaries with actual ratings

        Returns:
            Training metrics
        """
        if not SKLEARN_AVAILABLE:
            logger.warning("scikit-learn not available for training")
            return {}

        try:
            # Extract features and targets
            X = []
            y = []

            for movie in training_data:
                features = self.extract_features(movie)
                X.append(features.flatten())

                # Target is the final rating
                target = movie.get('final_rating') or movie.get('tomatometer_score', 0)
                y.append(target)

            X = np.array(X)
            y = np.array(y)

            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )

            # Scale features
            self.scaler.fit(X_train)
            X_train_scaled = self.scaler.transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)

            # Train model
            self.model.fit(X_train_scaled, y_train)

            # Evaluate
            train_score = self.model.score(X_train_scaled, y_train)
            test_score = self.model.score(X_test_scaled, y_test)

            # Save model
            import os
            os.makedirs(settings.ML_MODEL_PATH, exist_ok=True)
            joblib.dump(self.model, f"{settings.ML_MODEL_PATH}/rating_predictor.pkl")
            joblib.dump(self.scaler, f"{settings.ML_MODEL_PATH}/rating_scaler.pkl")

            logger.info(f"Model trained - Train R²: {train_score:.3f}, Test R²: {test_score:.3f}")

            return {
                "train_r2": float(train_score),
                "test_r2": float(test_score),
                "samples": len(X)
            }

        except Exception as e:
            logger.error(f"Training failed: {e}")
            return {}


class TrendAnalyzer:
    """Analyze trends in movie ratings over time"""

    @staticmethod
    def analyze_trend(analytics_data: List[Dict]) -> Dict[str, float]:
        """
        Analyze rating trends over time

        Args:
            analytics_data: List of analytics snapshots over time

        Returns:
            Trend statistics
        """
        if len(analytics_data) < 2:
            return {
                "trend": "insufficient_data",
                "velocity": 0.0,
                "acceleration": 0.0
            }

        # Sort by date
        sorted_data = sorted(analytics_data, key=lambda x: x['date'])

        # Extract scores and dates
        scores = [d.get('tomatometer_score', 0) for d in sorted_data]
        dates = [d['date'] for d in sorted_data]

        # Calculate velocity (rate of change)
        if len(scores) >= 2:
            time_diff = (dates[-1] - dates[0]).days or 1
            score_diff = scores[-1] - scores[0]
            velocity = score_diff / time_diff
        else:
            velocity = 0.0

        # Calculate acceleration (change in velocity)
        if len(scores) >= 3:
            mid_point = len(scores) // 2
            first_half_velocity = (scores[mid_point] - scores[0]) / ((dates[mid_point] - dates[0]).days or 1)
            second_half_velocity = (scores[-1] - scores[mid_point]) / ((dates[-1] - dates[mid_point]).days or 1)
            acceleration = second_half_velocity - first_half_velocity
        else:
            acceleration = 0.0

        # Determine trend
        if velocity > 0.5:
            trend = "rising"
        elif velocity < -0.5:
            trend = "falling"
        else:
            trend = "stable"

        return {
            "trend": trend,
            "velocity": float(velocity),
            "acceleration": float(acceleration),
            "current_score": float(scores[-1]),
            "initial_score": float(scores[0]),
            "peak_score": float(max(scores)),
            "lowest_score": float(min(scores))
        }

    @staticmethod
    def predict_future_score(analytics_data: List[Dict], days_ahead: int = 7) -> Dict[str, float]:
        """
        Predict future score based on trends

        Args:
            analytics_data: Historical analytics data
            days_ahead: Number of days to predict ahead

        Returns:
            Prediction with confidence interval
        """
        if len(analytics_data) < 2:
            return {"predicted_score": 0.0, "confidence_low": 0.0, "confidence_high": 0.0}

        trend = TrendAnalyzer.analyze_trend(analytics_data)
        current_score = trend['current_score']
        velocity = trend['velocity']

        # Simple linear extrapolation
        predicted_score = current_score + (velocity * days_ahead)
        predicted_score = np.clip(predicted_score, 0, 100)

        # Confidence interval (simplified)
        confidence_range = abs(velocity * days_ahead * 0.2)
        confidence_low = max(0, predicted_score - confidence_range)
        confidence_high = min(100, predicted_score + confidence_range)

        return {
            "predicted_score": float(predicted_score),
            "confidence_low": float(confidence_low),
            "confidence_high": float(confidence_high),
            "days_ahead": days_ahead
        }


# Global instances
rating_predictor = RatingPredictor()
trend_analyzer = TrendAnalyzer()
