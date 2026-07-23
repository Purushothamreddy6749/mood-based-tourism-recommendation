from flask import Blueprint, request, jsonify, session
import re

chatbot_bp = Blueprint('chatbot', __name__)

@chatbot_bp.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message', '').lower()
    trip_data = session.get('trip_data', {})
    
    mood = trip_data.get('mood', 'Happy')
    dest = trip_data.get('scope', 'destination')
    budget = trip_data.get('budget', 'your budget')
    
    response = "I'm not sure about that. Try asking about your budget, packing, or safety!"
    
    # Intent Detection (Rule-based)
    if any(x in user_message for x in ['hello', 'hi', 'hey']):
        response = f"Hello! I see you are feeling {mood}. How can I assist you with your trip?"
        
    elif 'budget' in user_message or 'cost' in user_message:
        response = f"You have set a budget of approx. Rs. {budget}. I recommend tracking your expenses on food and local travel to stay within limits."
        
    elif 'pack' in user_message or 'wear' in user_message:
        if mood == 'Adventurous':
            response = "Since you're going for an adventure, pack comfortable shoes, trekking gear, and a first-aid kit."
        elif mood == 'Devotional':
            response = "For spiritual places, please pack modest clothing. A shawl is always handy."
        else:
            response = "Pack light and comfortable clothes. Don't forget your camera!"
            
    elif 'safety' in user_message or 'safe' in user_message:
        response = "Your safety is a priority. Avoid isolated areas at night and keep emergency contacts saved. "
        if trip_data.get('companion') == 'Solo':
            response += "As a solo traveler, share your live location with family."
            
    elif 'food' in user_message or 'eat' in user_message:
        if mood == 'Hungry':
            response = "We have found some great restaurants for you! Check the itinerary page."
        else:
            response = "I suggest trying the local street food for an authentic experience."
            
    return jsonify({'response': response})
