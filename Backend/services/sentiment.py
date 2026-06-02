from services.sentiment_service import analyze_text_sentiment

def analyze_sentiment(text: str) -> int:
    """
    Returns 1 for positive, 0 for negative.
    # TODO (Teammate): Replace VADER with the custom Naive Bayes classifier.
    """
    return analyze_text_sentiment(text)
