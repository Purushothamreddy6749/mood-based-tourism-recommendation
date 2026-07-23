from app.utils.pdf_generator import create_pdf

# Mock Trip Data with Unicode budget value
trip_data = {
    'mood': 'Adventurous',
    'scope': 'National',
    'companion': 'Solo',
    'budget': '₹15,000'
}

# Mock New Itinerary Structure with special unicode characters (Rupee symbol, smart quotes, en-dash)
itinerary = {
    'places': [
        {
            'name': 'Great Himalayan National Park',
            'rating': '4.8',
            'distance': '120 km',
            'description': 'A beautiful national park featuring spectacular en-dash–, smart quotes ‘tester’ and Rupee symbol ₹.'
        }
    ],
    'day_1': {
        'title': 'Day 1: Trekking in Himalayas – Part 1',
        'morning': ['Explore the Valley', 'Enjoy local Himalayan tea'],
        'afternoon': ['Hike up to the viewpoint', 'Have a thali lunch cost ₹250'],
        'evening': ['Relax by the campfire', 'Savor a warm comfort dinner']
    }
}

try:
    pdf = create_pdf(trip_data, itinerary)
    pdf.output("test_output.pdf")
    print("SUCCESS: PDF compiled with Unicode characters without any UnicodeEncodeError!")
except Exception as e:
    print(f"FAILED: PDF Generation encountered an error: {e}")
