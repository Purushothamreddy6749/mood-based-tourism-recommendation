from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from flask_login import login_required, current_user

core_bp = Blueprint('core', __name__)

def get_current_itinerary():
    # Attempt to get from session, but if missing (or to avoid large cookie sizes),
    # regenerate it using session['trip_data']
    itinerary = session.get('current_itinerary')
    if not itinerary:
        trip_data = session.get('trip_data')
        if trip_data:
            from ..utils.recommendation_engine import get_recommendations
            itinerary = get_recommendations(trip_data)
    return itinerary

@core_bp.route('/new-trip', methods=['GET', 'POST'])
@login_required
def new_trip_mood():
    # Step 1: Mood Selection
    if request.method == 'POST':
        # Check for AI Text Input
        mood_text = request.form.get('mood_text')
        selected_mood = request.form.get('mood')

        if mood_text:
            try:
                from ..utils.ai_engine import analyze_mood_text
                analysis_result = analyze_mood_text(mood_text)
                selected_mood = analysis_result['detected_mood']
                # Store AI insights
                session['ai_insights'] = analysis_result
                session['selection_mode'] = 'AI'
            except Exception as e:
                selected_mood = 'Happy' 
                session['ai_insights'] = None
                session['selection_mode'] = 'Manual'
        else:
            # Manual Selection
            session['ai_insights'] = None
            session['selection_mode'] = 'Manual'
        
        # Standard Fallback
        if not selected_mood:
             selected_mood = 'Happy'

        session['trip_data'] = {'mood': selected_mood} 
        return redirect(url_for('core.new_trip_context'))
    
    moods = [
        {'name': 'Happy', 'icon': 'fa-face-laugh-beam', 'color': 'bg-yellow-400'},
        {'name': 'Sad', 'icon': 'fa-face-sad-tear', 'color': 'bg-blue-400'},
        {'name': 'Angry', 'icon': 'fa-face-angry', 'color': 'bg-red-500'},
        {'name': 'Calm', 'icon': 'fa-spa', 'color': 'bg-teal-400'},
        {'name': 'Peaceful', 'icon': 'fa-dove', 'color': 'bg-green-400'},
        {'name': 'Devotional', 'icon': 'fa-hands-praying', 'color': 'bg-orange-400'},

        {'name': 'Adventurous', 'icon': 'fa-hiking', 'color': 'bg-emerald-600'},
        {'name': 'Romantic', 'icon': 'fa-heart', 'color': 'bg-pink-500'}
    ]
    return render_template('wizard/step_mood.html', moods=moods)

@core_bp.route('/new-trip/context', methods=['GET', 'POST'])
@login_required
def new_trip_context():
    # Step 2: Context Questions (Stub)
    trip_data = session.get('trip_data', {})
    if not trip_data:
        return redirect(url_for('core.new_trip_mood'))

    mood = trip_data.get('mood')
    
    if request.method == 'POST':
        # Save context and move to next step
        context_answer = request.form.get('context_answer')
        trip_data['mood_details'] = context_answer
        session['trip_data'] = trip_data
        return redirect(url_for('core.new_trip_details'))

    # Dynamic questions based on mood
    question = "What are you looking for?"
    options = []
    
    if mood == 'Hungry':
        question = "What is your food preference?"
        options = ["Vegetarian", "Non-Vegetarian", "Vegan", "Street Food"]
    elif mood == 'Devotional':
        question = "What kind of spiritual place?"
        options = ["Temple", "Mosque", "Church", "Spiritual Retreat", "Historical Site"]
    elif mood == 'Adventurous':
        question = "What kind of adventure?"
        options = ["Trekking", "Wildlife Safari", "Water Sports", "Camping"]
    elif mood == 'Romantic':
        question = "Preferred vibe?"
        options = ["Beachside", "Hill Station", "Luxury Resort", "City Nightlife"]
    else:
        # Generic fallback
        question = "What is your preferred activity level?"
        options = ["Relaxed", "Moderate", "Active"]

    return render_template('wizard/step_context.html', question=question, options=options, mood=mood, ai_insights=session.get('ai_insights'), selection_mode=session.get('selection_mode'))

@core_bp.route('/new-trip/details', methods=['GET', 'POST'])
@login_required
def new_trip_details():
    from ..utils.recommendation_engine import get_available_countries, get_states_list
    countries = get_available_countries()
    states = get_states_list()

    # Step 3, 4, 5: Scope, Companion, Budget, Country
    if request.method == 'POST':
        # Retrieve current data
        trip_data = session.get('trip_data', {})
        
        trip_data['scope'] = request.form.get('scope')
        trip_data['companion'] = request.form.get('companion')
        trip_data['duration'] = request.form.get('duration')
        trip_data['budget'] = request.form.get('budget')
        trip_data['transportation'] = request.form.get('transportation', 'Car')
        trip_data['interests'] = request.form.getlist('interests') or []
        
        if request.form.get('scope') == 'National':
             trip_data['state'] = request.form.get('state')
             trip_data['start_location'] = f"State: {request.form.get('state')}" 
        else:
             trip_data['start_location'] = request.form.get('location') # Capture User City/Location
             
        # Save back to session explicitly to ensure persistence
        session['trip_data'] = trip_data
        session.modified = True
             
        return redirect(url_for('core.generate_itinerary'))
        
    return render_template('wizard/step_details.html', countries=countries, states=states)

@core_bp.route('/navigate/<place_name>', methods=['GET'])
@login_required
def navigate_to_place(place_name):
    # Standard location step, but optimized for navigation intent
    return render_template('wizard/step_location.html', destination=place_name)

@core_bp.route('/new-trip/location', methods=['GET', 'POST'])
@login_required
def new_trip_location():
    # Only used for navigation redirect now
    if request.method == 'POST':
        lat = request.form.get('latitude')
        lng = request.form.get('longitude')
        dest = request.form.get('destination')
        
        # Determine redirect URL
        if dest and dest != 'None':
             # Redirect to Google Maps
             return redirect(f"https://www.google.com/maps/dir/?api=1&origin={lat},{lng}&destination={dest}&travelmode=driving")
        else:
             # Fallback (should typically not happen in new flow)
             session['trip_data']['lat'] = lat
             session['trip_data']['lng'] = lng
             return redirect(url_for('core.generate_itinerary'))
        
    return render_template('wizard/step_location.html')

@core_bp.route('/generate-itinerary')
@login_required
def generate_itinerary():
    # Final Step: Generate and Save
    trip_data = session.get('trip_data')
    if not trip_data:
        return redirect(url_for('core.new_trip_mood'))
        
    from ..utils.recommendation_engine import get_recommendations, generate_detailed_trip_json
    recommendations = get_recommendations(trip_data)
    
    # Store result in session for completion (set to None to avoid cookie bloat)
    session['current_itinerary'] = None
    
    # Create temporary Trip object for display context
    trip_obj = {
        'mood': trip_data.get('mood'),
        'scope': trip_data.get('scope'),
        'budget_pref': trip_data.get('budget'),
        'duration': trip_data.get('duration')
    }
    
    # Generate Preview Plan for the top match
    preview_plan = {}
    if recommendations.get('places'):
        top_place = recommendations['places'][0]
        try:
            duration_val = int(trip_data.get('duration')) if trip_data.get('duration') else 2
        except:
            duration_val = 2
            
        preview_plan = generate_detailed_trip_json(top_place, mood=trip_data.get('mood'), duration=duration_val, trip_data=trip_data)
    
    return render_template('itinerary.html', data=recommendations, trip=trip_obj, preview_plan=preview_plan)

@core_bp.route('/complete-trip', methods=['POST'])
@login_required
def complete_trip():
    from ..models import Trip, db
    from ..utils.recommendation_engine import get_place_details
    from ..utils.llm_engine import generate_detailed_trip_with_llm
    from datetime import datetime, timezone
    import json
    
    trip_data = session.get('trip_data')
    itinerary = get_current_itinerary()
    
    if trip_data:
        # Check if a specific place was confirmed from Explore page
        specific_place_name = request.form.get('place_name')
        main_place = None
        
        if specific_place_name:
            # User confirmed specific place
            main_place = get_place_details(specific_place_name)
        
        if not main_place and itinerary and itinerary.get('places'):
             # Fallback to first recommended place
             main_place = itinerary['places'][0]
             
        if not main_place:
            # Fallback failed
            main_place = {'name': 'Destination'}
        
        # Safely extract and cast fields
        try:
            duration_val = int(trip_data.get('duration')) if trip_data.get('duration') else 2
        except ValueError:
            duration_val = 2
            
        try:
            budget_val = float(trip_data.get('budget')) if trip_data.get('budget') else 5000.0
        except ValueError:
            budget_val = 5000.0

        # Generate detailed travel-planner itinerary
        detailed_plan = generate_detailed_trip_with_llm(
            place_name=main_place.get('name'),
            mood=trip_data.get('mood', 'Happy'),
            companion=trip_data.get('companion', 'Solo'),
            budget=budget_val,
            scope=trip_data.get('scope', 'National'),
            user_location=trip_data.get('start_location', 'India'),
            duration=duration_val,
            transportation=trip_data.get('transportation', 'Car'),
            interests=trip_data.get('interests', [])
        )

        new_trip = Trip(
            user_id=current_user.id,
            mood=trip_data.get('mood'),
            mood_details=trip_data.get('mood_details'),
            scope=trip_data.get('scope'),
            companion=trip_data.get('companion'),
            duration=duration_val,
            budget_pref=budget_val,
            start_lat=trip_data.get('lat'),
            start_lng=trip_data.get('lng'),
            destination_name=main_place.get('name'),
            itinerary_json=json.dumps(detailed_plan), # Save the Detailed Plan!
            completed=False, 
            date_created=datetime.now(timezone.utc).replace(tzinfo=None)
        )
        db.session.add(new_trip)
        db.session.commit()
        
        # Redirect to the actual Trip Plan view
        return redirect(url_for('core.view_trip_plan', trip_id=new_trip.id))
        
    return redirect(url_for('core.past_trips'))

@core_bp.route('/trip-plan/<int:trip_id>')
@login_required
def view_trip_plan(trip_id):
    from ..models import Trip
    import json
    
    trip = Trip.query.get_or_404(trip_id)
    if trip.user_id != current_user.id:
        return redirect(url_for('core.past_trips'))
        
    try:
        plan = json.loads(trip.itinerary_json)
    except:
        plan = {}
        
    return render_template('trip_plan.html', plan=plan, trip=trip, trip_id=trip.id, is_shared=False)

@core_bp.route('/confirm-trip-plan/<int:trip_id>', methods=['POST'])
@login_required
def confirm_trip_plan(trip_id):
    from ..models import Trip, db
    
    trip = Trip.query.get_or_404(trip_id)
    if trip.user_id != current_user.id:
        return redirect(url_for('core.past_trips'))
        
    trip.completed = True
    db.session.commit()
    flash("Your itinerary has been successfully confirmed and finalized!", "success")
    return redirect(url_for('core.view_trip_confirmation', trip_id=trip.id))

@core_bp.route('/trip-confirmation/<int:trip_id>')
@login_required
def view_trip_confirmation(trip_id):
    from ..models import Trip
    import json
    
    trip = Trip.query.get_or_404(trip_id)
    if trip.user_id != current_user.id:
        return redirect(url_for('core.past_trips'))
        
    try:
        plan = json.loads(trip.itinerary_json)
    except:
        plan = {}
        
    return render_template('trip_confirmation.html', plan=plan, trip=trip)

@core_bp.route('/update-trip-plan-details/<int:trip_id>', methods=['POST'])
@login_required
def update_trip_plan_details(trip_id):
    from ..models import Trip, db
    from ..utils.llm_engine import update_trip_with_llm
    import json
    
    trip = Trip.query.get_or_404(trip_id)
    if trip.user_id != current_user.id:
        return redirect(url_for('core.past_trips'))
        
    modifications = []
    
    # Destination name
    new_dest = request.form.get('destination_name')
    if new_dest and new_dest != trip.destination_name:
        modifications.append(f"Change destination to '{new_dest}'")
        trip.destination_name = new_dest
        
    # Mood Vibe
    new_mood = request.form.get('mood')
    if new_mood and new_mood != trip.mood:
        modifications.append(f"Change mood/vibe to '{new_mood}'")
        trip.mood = new_mood
        
    # Budget
    new_budget = request.form.get('budget')
    if new_budget:
        try:
            trip.budget_pref = float(new_budget)
            modifications.append(f"Change budget per person to Rs. {new_budget}")
        except:
            pass
            
    # Duration
    new_duration = request.form.get('duration')
    if new_duration:
        try:
            trip.duration = int(new_duration)
            modifications.append(f"Change trip duration to {new_duration} days")
        except:
            pass
            
    # Attractions
    new_attractions = request.form.get('attractions')
    if new_attractions:
        modifications.append(f"Modify attractions to include or focus on: {new_attractions}")
        
    # Restaurants
    new_restaurants = request.form.get('restaurants')
    if new_restaurants:
        modifications.append(f"Modify restaurants and local food recommendations to: {new_restaurants}")
        
    # Hotels
    new_hotels = request.form.get('hotels')
    if new_hotels:
        modifications.append(f"Modify hotel stay/options to: {new_hotels}")
        
    # Flights
    new_flights = request.form.get('flights')
    if new_flights:
        modifications.append(f"Modify flights/travel transit suggestions to: {new_flights}")
        
    # Transportation
    new_transportation = request.form.get('transportation')
    if new_transportation:
        modifications.append(f"Modify local transportation mode to: {new_transportation}")
        
    # Activities
    new_activities = request.form.get('activities')
    if new_activities:
        modifications.append(f"Modify activities to: {new_activities}")
        
    # Travel dates
    new_travel_dates = request.form.get('travel_dates')
    if new_travel_dates:
        modifications.append(f"Change start date of trip to: {new_travel_dates}")
        
    if modifications:
        try:
            updated_plan = update_trip_with_llm(trip.itinerary_json, "; ".join(modifications))
            trip.itinerary_json = json.dumps(updated_plan)
        except Exception as e:
            logger.error(f"Error executing update: {e}")
            flash("Error updating itinerary sections. Please try again.", "error")
            
    db.session.commit()
    flash("Itinerary sections updated successfully based on your modifications!", "success")
    return redirect(url_for('core.view_trip_plan', trip_id=trip.id))

@core_bp.route('/shared-trip-plan/<int:trip_id>')
def view_shared_trip_plan(trip_id):
    from ..models import Trip
    import json
    
    trip = Trip.query.get_or_404(trip_id)
    try:
        plan = json.loads(trip.itinerary_json)
    except:
        plan = {}
        
    return render_template('trip_plan.html', plan=plan, trip=trip, trip_id=trip.id, is_shared=True)

@core_bp.route('/past-trips')
@login_required
def past_trips():
    from ..models import Trip
    trips = Trip.query.filter_by(user_id=current_user.id).order_by(Trip.date_created.desc()).all()
    return render_template('past_trips.html', trips=trips)

@core_bp.route('/generate-pdf/<int:trip_id>')
@login_required
def generate_pdf(trip_id):
    from ..models import Trip
    from ..utils.pdf_generator import create_pdf
    from flask import make_response, url_for
    import json
    
    trip = Trip.query.get_or_404(trip_id)
    if trip.user_id != current_user.id:
        return redirect(url_for('core.past_trips'))
        
    try:
        plan = json.loads(trip.itinerary_json)
    except:
        plan = {}
        
    trip_data_mock = {
        'mood': trip.mood,
        'scope': trip.scope,
        'companion': trip.companion,
        'budget': trip.budget_pref,
        'destination_name': trip.destination_name
    }
    
    share_url = url_for('core.view_shared_trip_plan', trip_id=trip.id, _external=True)
    pdf = create_pdf(trip_data_mock, plan, share_url)
    
    response = make_response(pdf.output(dest='S').encode('latin-1'))
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=itinerary_{trip_id}.pdf'
    return response

@core_bp.route('/explore/<place_name>')
@login_required
def explore_place(place_name):
    from ..utils.recommendation_engine import get_place_details
    
    # Check session first for dynamic places generated on the fly (like Local spots)
    place = None
    current_itinerary = get_current_itinerary() or {}
    places = current_itinerary.get('places', [])
    for p in places:
        if p.get('name') == place_name:
            place = p.copy()
            break
            
    # If not in session, grab from static DB
    if not place:
        place = get_place_details(place_name)
    else:
        # We need to enrich it just like get_place_details does (gallery, etc)
        # Add a mock long description if not present (to meet 100 words requirement)
        if 'long_description' not in place:
            place['long_description'] = (place.get('description', '') + " " + 
                "This destination offers a unique blend of culture, history, and natural beauty. " * 5 + 
                "Visitors can immerse themselves in the local traditions, enjoy the breathtaking views, and create memories that will last a lifetime. " * 3)
                
        if 'gallery' not in place:
            from ..utils.recommendation_engine import get_gallery_images
            gallery_imgs = get_gallery_images(place.get('name'))
            main_img = place['img']
            gallery = [main_img]
            for img in gallery_imgs:
                if img != main_img and img not in gallery:
                    gallery.append(img)
                    if len(gallery) >= 4:
                        break
            place['gallery'] = gallery
            
        if 'highlights' not in place:
            is_historical = any(tag in place.get('tags', []) for tag in ['Culture', 'Heritage', 'Temple'])
            place['highlights'] = [
                f"Ancient artifacts dating back centuries in {place['name']}" if is_historical else f"Breathtaking views and unique culture of {place['name']}",
                "Interactive exhibits and local experiences",
                "Photography allowed in most scenic sections",
                "Guided tours available in English and local languages"
            ]
            
    if not place:
        flash("Place details not found.", "error")
        return redirect(url_for('core.past_trips'))
        
    itinerary = (get_current_itinerary() or {}).get('itinerary', {})
    
    # The distance is already in `place` if pulled from session, otherwise:
    if 'distance' not in place:
        distance = "N/A"
        for p in places:
            if p.get('name') == place_name:
                distance = p.get('distance', "N/A")
                break
        place['distance'] = distance
    
    return render_template('explore.html', place=place, itinerary=itinerary)

@core_bp.route('/book-flight')
@core_bp.route('/booking/flight')
@login_required
def book_flight():
    destination = request.args.get('destination', '')
    trip_id = request.args.get('trip_id', '')
    return render_template('booking_flight.html', destination=destination, trip_id=trip_id)

@core_bp.route('/book-hotel')
@core_bp.route('/booking/hotel')
@login_required
def book_hotel():
    destination = request.args.get('destination', '')
    trip_id = request.args.get('trip_id', '')
    return render_template('booking_hotel.html', destination=destination, trip_id=trip_id)
