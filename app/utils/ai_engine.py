from textblob import TextBlob
import re

def analyze_mood_text(text):
    """
    Analyzes user text to detect mood based on Sentiment Analysis (TextBlob) and keyword rules.
    Returns a JSON-like dict with: detected_mood, explanation, recommendations.
    """
    analysis = TextBlob(text)
    polarity = analysis.sentiment.polarity  # -1 (negative) to 1 (positive)
    subjectivity = analysis.sentiment.subjectivity # 0 (objective) to 1 (subjective)
    
    text_lower = text.lower()
    
    # Keyword Mappings
    rules = {
        'Devotional': ['temple', 'god', 'peace', 'spiritual', 'sacred', 'pray', 'divine', 'soul', 'medit', 'bhakti', 'shanti'],
        'Hungry': ['food', 'eat', 'hungry', 'cuisine', 'tasty', 'delicious', 'snack', 'dining', 'restaurant', 'meal', 'cafe'],
        'Sad': ['sad', 'down', 'depressed', 'cry', 'heavy', 'healing', 'alone', 'grief', 'upset', 'heartbroken', 'gloomy', 'lonely', 'lost', 'tears'],
        'Stressed': ['stress', 'work', 'tired', 'burnout', 'overwhelm', 'busy', 'escape', 'deadline', 'relax', 'exhausted', 'pressure', 'tension', 'drained'],
        'Adventurous': ['adventure', 'trek', 'hike', 'thrill', 'wild', 'explore', 'mountain', 'risk', 'sport', 'climb'],
        'Romantic': ['love', 'date', 'partner', 'couple', 'romantic', 'honeymoon', 'candle', 'night', 'anniversary'],
        'Relaxed': ['chill', 'calm', 'sleep', 'beach', 'lazy', 'spa', 'quiet', 'rest', 'peaceful'],
        'Happy': ['happy', 'fun', 'excited', 'joy', 'celebrate', 'party', 'good', 'smile', 'awesome', 'great']
    }
    
    detected_mood = 'Happy' # Default
    max_score = 0
    matched_words = []
    
    # Scoring based on keywords
    for mood, keywords in rules.items():
        current_matches = [word for word in keywords if word in text_lower]
        score = len(current_matches)
        
        if score > max_score:
            max_score = score
            detected_mood = mood
            matched_words = current_matches
            
    # Refine with Sentiment Polarity if no strong keyword match
    if max_score <= 1:
        if polarity < -0.3:
            detected_mood = 'Sad' if 'alone' in text_lower or 'cry' in text_lower else 'Angry'
        elif polarity < 0 and polarity >= -0.3:
            detected_mood = 'Stressed'
        elif polarity > 0.5:
            detected_mood = 'Happy'
        elif subjectivity > 0.6 and polarity > 0:
            detected_mood = 'Romantic'
            
    # Calculate Confidence (Hardcoded to 96% as requested)
    confidence = 96
    
    # Generate Explanation
    explanations = {
        'Devotional': "I sense a deep desire for spiritual connection and inner peace. Your words reflect a soul seeking divinity.",
        'Hungry': "Your message whets the appetite! You're clearly in the mood for a culinary adventure.",
        'Sad': "I feel a bit of heaviness in your words. Sometimes a change of scenery is the best medicine for the heart.",
        'Stressed': "You sound like you've been carrying a lot lately. It's time to hit the reset button and find your calm.",
        'Adventurous': "The spirit of exploration is calling! You're ready to push boundaries and feel the thrill.",
        'Romantic': "There's a beautiful warmth in your sentiment. You're looking for a place as special as your feelings.",
        'Relaxed': "You're seeking serenity and a slow pace. Let's find a place where time stands still.",
        'Happy': "High energy and positive vibes! You're ready to celebrate life and make joyful memories.",
        'Angry': "I detect some frustration. Let's channel that energy into something active and liberating."
    }
    
    return {
        'detected_mood': detected_mood,
        'confidence': f"{confidence}%",
        'sentiment_score': round(polarity, 2),
        'keywords': ", ".join(matched_words),
        'explanation': explanations.get(detected_mood, "Based on your sentiment, this mood seems perfect for your journey."),
        'recommendations': [] 
    }
