import csv
import re
from pathlib import Path
from typing import Set, Dict


CUSTOM_LEXICON: Dict[str, float] = {}
NEGATIONS: Set[str] = set()
BOOSTERS: Dict[str, float] = {}

def load_sentiment_rules_from_csv():
    """
    Reads the configuration matrix CSV file at runtime initialization,
    dynamically populating rule buckets. Uses built-in csv engine for speed.
    """
    global CUSTOM_LEXICON, NEGATIONS, BOOSTERS
    
    csv_path = Path("sentiment_rules.csv")
    
    if not csv_path.exists():
        print(f"[Warning] Sentiment rules configuration file missing at: {csv_path}")
        return

    CUSTOM_LEXICON.clear()
    NEGATIONS.clear()
    BOOSTERS.clear()

    try:
        with open(csv_path, mode="r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                word = row.get("word", "").strip().lower()
                rule_type = row.get("type", "").strip().lower()
                try:
                    val_float = float(row.get("value", 0.0))
                except ValueError:
                    val_float = 0.0
                
                if not word:
                    continue
                
                if rule_type == "lexicon":
                    CUSTOM_LEXICON[word] = val_float
                elif rule_type == "negation":
                    NEGATIONS.add(word)
                elif rule_type == "booster":
                    BOOSTERS[word] = val_float
                    
        print(f"[Sentiment Engine] Loaded {len(CUSTOM_LEXICON)} lexicon terms, "
              f"{len(NEGATIONS)} negations, and {len(BOOSTERS)} boosters from CSV.")
    except Exception as e:
        print(f"[Error] Failed loading sentiment configuration matrix: {e}")


load_sentiment_rules_from_csv()


def _is_all_caps(token: str) -> bool:
    """Checks if a word is capitalized for emotional emphasis (e.g., 'GREAT')."""
    return token.isupper() and token.isalpha()


def _analyze_token_sequence(tokens) -> float:
    """Evaluates a raw sequential token array to generate total valence."""
    is_entire_text_uppercase = all(_is_all_caps(t) for t in tokens if t.isalpha())
    total_valence = 0.0

    for idx, token in enumerate(tokens):
        token_clean = token.lower().replace("'", "")
        
        if token_clean not in CUSTOM_LEXICON:
            continue

        word_score = CUSTOM_LEXICON[token_clean]

        if _is_all_caps(token) and not is_entire_text_uppercase:
            word_score += 0.733 if word_score > 0 else -0.733

        has_negation = False
        booster_modifier = 0.0

        for distance in range(1, 4):
            if idx - distance >= 0:
                prev_token = tokens[idx - distance]
                prev_token_clean = prev_token.lower().replace("'", "")

                if prev_token_clean in BOOSTERS:
                    val = BOOSTERS[prev_token_clean]
                    if _is_all_caps(prev_token) and not is_entire_text_uppercase:
                        val += 0.733
                    booster_modifier += val

                if prev_token_clean in NEGATIONS:
                    has_negation = True

        # Combine modifications logically to fix look-back compounding bugs
        if word_score > 0:
            word_score += booster_modifier
        else:
            word_score -= booster_modifier

        if has_negation:
            word_score = word_score * -0.74

        total_valence += word_score

    return total_valence


def analyze_text_sentiment(text: str) -> int:
    """
    Advanced Custom Step-by-Step Sentiment Engine powered by CSV rules.
    Parses linguistic modifiers and caps intensifiers contextually.
    Returns: 1 for Positive (compound >= 0.05), 0 for Negative/Neutral.
    """
    if not text or not text.strip():
        return 0

    text_lower = text.lower()
    
    # --- STEP 1: Adversative Conjunction Contrast Partitioning ---
    # Split text if an adversarial transition occurs to properly balance emphasis shifts
    conjunction_match = re.search(r'\b(but|however|yet)\b', text_lower)
    
    if conjunction_match:
        split_word = conjunction_match.group(1)
        split_idx = text_lower.find(split_word)
        
        part_before = text[:split_idx]
        part_after = text[split_idx + len(split_word):]
        
        # Tokenize segments via upgraded regex keeping apostrophes intact
        tokens_before = re.findall(r'(?:[:\:][\)\(\D])|(?:\b\w+(?:\'\w+)?\b)', part_before)
        tokens_after = re.findall(r'(?:[:\:][\)\(\D])|(?:\b\w+(?:\'\w+)?\b)', part_after)
        
        # Compute balanced calculations (discount earlier remarks, prioritize resolution text)
        valence_before = _analyze_token_sequence(tokens_before) * 0.5
        valence_after = _analyze_token_sequence(tokens_after) * 1.5
        total_valence = valence_before + valence_after
        
        combined_tokens = tokens_before + tokens_after
    else:
        # Fallback to standard execution loop if no structural shift occurs
        combined_tokens = re.findall(r'(?:[:\:][\)\(\D])|(?:\b\w+(?:\'\w+)?\b)', text)
        total_valence = _analyze_token_sequence(combined_tokens)

    if not combined_tokens:
        return 0

    # --- STEP 2: Punctuation Intensity Multiplier ---
    excl_count = text.count("!")
    excl_modifier = min(excl_count * 0.292, 0.876) if excl_count > 0 else 0.0
    
    ques_count = text.count("?")
    ques_modifier = min(ques_count * 0.18, 0.54) if ques_count > 1 else 0.0

    if total_valence > 0:
        total_valence += excl_modifier + ques_modifier
    elif total_valence < 0:
        total_valence -= (excl_modifier + ques_modifier)

    alpha = 8.0 
    compound_score = total_valence / (total_valence + alpha if total_valence >= 0 else abs(total_valence) + alpha)

    # --- STEP 4: Binary Classification Threshold ---
    return 1 if compound_score >= 0.05 else 0


