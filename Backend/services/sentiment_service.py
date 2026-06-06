import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from pathlib import Path

try:
    sia = SentimentIntensityAnalyzer()
except LookupError:
    print("Initializing NLTK local data directories...")
    nltk.download('vader_lexicon', quiet=True)
    sia = SentimentIntensityAnalyzer()

def analyze_text_sentiment(text: str) -> int:
    
    if not text or not text.strip():
        return 0  
        
    scores = sia.polarity_scores(text)
    compound_score = scores.get("compound", 0.0)
    
    if compound_score >= 0.05:
        return 1
    else:
        return 0