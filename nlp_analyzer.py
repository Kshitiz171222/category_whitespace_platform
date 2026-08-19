import re

# Lexicon lists for sentiment analysis
POSITIVE_WORDS = {
    'love', 'great', 'amazing', 'effective', 'soft', 'cleared', 'smooth', 'recommend', 
    'healthy', 'best', 'good', 'nice', 'awesome', 'perfect', 'improved', 'growth',
    'soothing', 'calmed', 'hydrating', 'moisturizing', 'nourishing', 'glowing'
}

NEGATIVE_WORDS = {
    'greasy', 'sticky', 'burn', 'irritation', 'dry', 'bad', 'terrible', 'worst', 
    'useless', 'waste', 'complaint', 'itchy', 'dryness', 'shedding', 'oily', 'clogged',
    'rash', 'redness', 'pain', 'expensive', 'heavy', 'smells', 'unpleasant'
}

THEME_KEYWORDS = {
    "ingredient": {
        "rosemary": ["rosemary", "rosmarinus"],
        "niacinamide": ["niacinamide", "vitamin b3"],
        "salicylic acid": ["salicylic", "salicylic acid", "bha"],
        "tea tree": ["tea tree", "melaleuca"],
        "caffeine": ["caffeine"],
        "biotin": ["biotin"],
        "hyaluronic acid": ["hyaluronic", "hyaluronic acid", "ha"]
    },
    "format": {
        "serum": ["serum", "serums"],
        "spray": ["spray", "sprays", "mist"],
        "dropper": ["dropper", "pipette"],
        "oil": ["oil", "oils"],
        "cream": ["cream", "lotion", "gel"]
    },
    "fragrance": {
        "lavender": ["lavender"],
        "citrus": ["citrus", "orange", "lemon", "lime"],
        "mint": ["mint", "peppermint", "menthol"],
        "rose": ["rose"],
        "tea tree": ["tea tree"],
        "unscented": ["unscented", "fragrance free", "no smell"]
    },
    "complaint": {
        "greasy": ["greasy", "oily", "heavy"],
        "sticky": ["sticky", "tacky"],
        "burn": ["burn", "burning", "stinging"],
        "irritation": ["irritation", "redness", "itchy", "itchiness", "rash"],
        "dry": ["dry", "drying", "dryness"]
    }
}

def analyze_sentiment(text: str) -> tuple[float, str]:
    if not text:
        return 0.0, "neutral"
        
    text_lower = text.lower()
    words = re.findall(r'[a-z]+', text_lower)
    
    pos_count = sum(1 for w in words if w in POSITIVE_WORDS)
    neg_count = sum(1 for w in words if w in NEGATIVE_WORDS)
    
    total = pos_count + neg_count
    if total == 0:
        return 0.0, "neutral"
        
    score = (pos_count - neg_count) / float(total)
    
    if score > 0.15:
        label = "positive"
    elif score < -0.15:
        label = "negative"
    else:
        label = "neutral"
        
    return round(score, 2), label

def extract_themes(text: str) -> list[dict]:
    if not text:
        return []
        
    text_lower = text.lower()
    themes = []
    
    for theme_type, names_dict in THEME_KEYWORDS.items():
        for theme_name, keywords in names_dict.items():
            for kw in keywords:
                # Use word boundary search
                if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                    themes.append({
                        "theme_type": theme_type,
                        "theme_name": theme_name
                    })
                    break # Add only once per post
                    
    return themes
