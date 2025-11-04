"""
Sentiment analysis using transformer models
"""
from typing import Dict, List, Optional
import numpy as np
from loguru import logger

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("Transformers not available, sentiment analysis will be disabled")

from app.core.config import settings


class SentimentAnalyzer:
    """Sentiment analyzer using pre-trained transformer models"""

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.ML_SENTIMENT_MODEL
        self.device = "cuda" if settings.ML_USE_GPU and torch.cuda.is_available() else "cpu"
        self.pipeline = None
        self.initialized = False

        if TRANSFORMERS_AVAILABLE:
            self._initialize_model()

    def _initialize_model(self):
        """Initialize the sentiment analysis pipeline"""
        try:
            logger.info(f"Loading sentiment model: {self.model_name}")
            self.pipeline = pipeline(
                "sentiment-analysis",
                model=self.model_name,
                device=0 if self.device == "cuda" else -1,
                truncation=True,
                max_length=512
            )
            self.initialized = True
            logger.info(f"Sentiment model loaded successfully on {self.device}")
        except Exception as e:
            logger.error(f"Failed to load sentiment model: {e}")
            self.initialized = False

    def analyze(self, text: str) -> Dict[str, float]:
        """
        Analyze sentiment of a single text

        Args:
            text: Input text

        Returns:
            Dictionary with 'label' and 'score'
        """
        if not self.initialized:
            logger.warning("Sentiment analyzer not initialized, returning neutral")
            return {"label": "NEUTRAL", "score": 0.5}

        try:
            result = self.pipeline(text[:512])[0]  # Limit text length

            # Normalize labels
            label = result['label'].upper()
            score = result['score']

            # Convert to positive/negative scale (-1 to 1)
            if label in ['NEGATIVE', 'NEG']:
                sentiment_score = -score
            elif label in ['POSITIVE', 'POS']:
                sentiment_score = score
            else:
                sentiment_score = 0.0

            return {
                "label": label,
                "score": score,
                "sentiment_score": sentiment_score
            }

        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            return {"label": "NEUTRAL", "score": 0.5, "sentiment_score": 0.0}

    def analyze_batch(self, texts: List[str]) -> List[Dict[str, float]]:
        """
        Analyze sentiment of multiple texts

        Args:
            texts: List of input texts

        Returns:
            List of dictionaries with sentiment results
        """
        if not self.initialized:
            logger.warning("Sentiment analyzer not initialized")
            return [{"label": "NEUTRAL", "score": 0.5, "sentiment_score": 0.0}] * len(texts)

        try:
            # Process in batches
            batch_size = settings.ML_BATCH_SIZE
            results = []

            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                batch_results = self.pipeline([t[:512] for t in batch])

                for result in batch_results:
                    label = result['label'].upper()
                    score = result['score']

                    if label in ['NEGATIVE', 'NEG']:
                        sentiment_score = -score
                    elif label in ['POSITIVE', 'POS']:
                        sentiment_score = score
                    else:
                        sentiment_score = 0.0

                    results.append({
                        "label": label,
                        "score": score,
                        "sentiment_score": sentiment_score
                    })

            return results

        except Exception as e:
            logger.error(f"Batch sentiment analysis failed: {e}")
            return [{"label": "NEUTRAL", "score": 0.5, "sentiment_score": 0.0}] * len(texts)

    def aggregate_sentiments(self, sentiments: List[Dict[str, float]]) -> Dict[str, float]:
        """
        Aggregate multiple sentiment scores

        Args:
            sentiments: List of sentiment dictionaries

        Returns:
            Aggregated sentiment statistics
        """
        if not sentiments:
            return {
                "mean_score": 0.0,
                "median_score": 0.0,
                "std_score": 0.0,
                "positive_ratio": 0.0,
                "negative_ratio": 0.0,
                "neutral_ratio": 0.0
            }

        scores = [s.get('sentiment_score', 0.0) for s in sentiments]
        labels = [s.get('label', 'NEUTRAL') for s in sentiments]

        positive_count = sum(1 for label in labels if label in ['POSITIVE', 'POS'])
        negative_count = sum(1 for label in labels if label in ['NEGATIVE', 'NEG'])
        neutral_count = len(labels) - positive_count - negative_count

        total = len(labels)

        return {
            "mean_score": float(np.mean(scores)),
            "median_score": float(np.median(scores)),
            "std_score": float(np.std(scores)),
            "positive_ratio": positive_count / total if total > 0 else 0.0,
            "negative_ratio": negative_count / total if total > 0 else 0.0,
            "neutral_ratio": neutral_count / total if total > 0 else 0.0,
            "total_reviews": total
        }


# Global instance
sentiment_analyzer = SentimentAnalyzer()
