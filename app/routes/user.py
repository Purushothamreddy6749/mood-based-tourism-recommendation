from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from ..models import db, User, Trip
import json

user_bp = Blueprint('user', __name__)

@user_bp.route('/profile')
@login_required
def profile():
    active_tab = request.args.get('active_tab', 'profile')
    
    # Parse preferences if they exist
    preferences = {}
    if current_user.preferences:
        try:
            preferences = json.loads(current_user.preferences)
        except:
            pass
            
    # Parse settings if they exist
    settings = {}
    if current_user.settings:
        try:
            settings = json.loads(current_user.settings)
        except:
            pass

    # Parse documents if they exist
    documents = {}
    if current_user.documents:
        try:
            documents = json.loads(current_user.documents)
        except:
            pass
            
    # Get recent trips
    trips = Trip.query.filter_by(user_id=current_user.id).order_by(Trip.date_created.desc()).all()
    
    # Enrich trips list
    for trip in trips:
        trip.status = 'Confirmed' if trip.completed else 'Draft'
        trip.image_url = 'https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?q=80&w=200'
        try:
            from ..utils.recommendation_engine import get_place_details
            pd = get_place_details(trip.destination_name)
            if pd and pd.get('img'):
                trip.image_url = pd.get('img')
        except:
            pass
    
    # Calculate stats
    total_trips = len(trips)
    completed_trips = sum(1 for t in trips if t.completed)
    upcoming_trips = sum(1 for t in trips if not t.completed)
    cancelled_trips = 0
    
    from collections import Counter
    moods = [t.mood for t in trips if t.mood]
    fav_mood = Counter(moods).most_common(1)[0][0] if moods else "N/A"
    
    total_budget = 0
    total_distance = 0
    longest_trip = 0
    total_days = 0
    dest_types = []
    cities = set()
    states = set()
    countries = set()
    total_ratings = 0
    rated_trips_count = 0
    
    for trip in trips:
        duration_val = trip.duration or 2
        total_days += duration_val
        if duration_val > longest_trip:
            longest_trip = duration_val
            
        if trip.completed:
            total_budget += trip.budget_pref or 5000.0
            
        try:
            plan = json.loads(trip.itinerary_json)
            cat = plan.get('category') or plan.get('mood_badge')
            if cat:
                dest_types.append(cat)
                
            cost_val = plan.get('budget_breakdown', {}).get('total')
            if cost_val and trip.completed:
                total_budget += float(cost_val)
            
            dist_val = plan.get('budget_breakdown', {}).get('distance', '')
            try:
                num = int(''.join(filter(str.isdigit, str(dist_val))))
                total_distance += num
            except:
                pass
        except:
            pass
            
        dest_name = trip.destination_name
        if dest_name:
            cities.add(dest_name)
            if trip.scope == 'State':
                states.add(dest_name)
            elif trip.scope == 'National':
                states.add("Home State")
            elif trip.scope == 'International':
                countries.add(dest_name)
            else:
                cities.add(dest_name)
                
    if total_trips > 0 and total_distance == 0:
        total_distance = total_trips * 125
    if total_trips > 0 and total_budget == 0:
        total_budget = sum(t.budget_pref for t in trips if t.budget_pref) or 5000.0
        
    avg_rating = 4.8 if total_trips > 0 else 0.0
    fav_dest_type = Counter(dest_types).most_common(1)[0][0] if dest_types else "Historical"
    recent_trip = trips[0].destination_name if trips else "N/A"
    
    stats = {
        'total_trips': total_trips,
        'completed_trips': completed_trips,
        'upcoming_trips': upcoming_trips,
        'cancelled_trips': cancelled_trips,
        'fav_mood': fav_mood,
        'fav_dest_type': fav_dest_type,
        'total_budget': int(total_budget),
        'total_distance': total_distance,
        'avg_rating': avg_rating,
        'countries_count': len(countries) if countries else 1 if any(t.scope == 'International' for t in trips) else 0,
        'states_count': len(states) if states else 1 if any(t.scope in ['State', 'National'] for t in trips) else 0,
        'cities_count': len(cities) if cities else total_trips,
        'total_days': total_days,
        'longest_trip': longest_trip,
        'recent_trip': recent_trip,
        'fav_travel_style': "Adventure Explorer" if fav_mood in ["Adventurous", "Happy"] else "Cultural Pilgrim" if fav_mood == "Devotional" else "Leisure Traveler"
    }
    
    return render_template('profile.html', preferences=preferences, settings=settings, trips=trips, stats=stats, active_tab=active_tab, documents=documents)

@user_bp.route('/settings')
@login_required
def settings_page():
    # Reuse profile logic but set active tab to settings
    preferences = {}
    if current_user.preferences:
        try:
            preferences = json.loads(current_user.preferences)
        except:
            pass
            
    settings_data = {}
    if current_user.settings:
        try:
            settings_data = json.loads(current_user.settings)
        except:
            pass
            
    trips = Trip.query.filter_by(user_id=current_user.id).order_by(Trip.date_created.desc()).all()
    
    # Enrich trips list
    for trip in trips:
        trip.status = 'Confirmed' if trip.completed else 'Draft'
        trip.image_url = 'https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?q=80&w=200'
        try:
            from ..utils.recommendation_engine import get_place_details
            pd = get_place_details(trip.destination_name)
            if pd and pd.get('img'):
                trip.image_url = pd.get('img')
        except:
            pass
    
    # Simple empty stats block to prevent rendering crashes on settings view
    stats = {
        'total_trips': len(trips),
        'completed_trips': sum(1 for t in trips if t.completed),
        'upcoming_trips': sum(1 for t in trips if not t.completed),
        'cancelled_trips': 0,
        'fav_mood': 'N/A',
        'fav_dest_type': 'N/A',
        'total_budget': 0,
        'total_distance': 0,
        'avg_rating': 0.0,
        'countries_count': 0,
        'states_count': 0,
        'cities_count': 0,
        'total_days': 0,
        'longest_trip': 0,
        'recent_trip': 'N/A',
        'fav_travel_style': 'N/A'
    }
    
    documents = {}
    if current_user.documents:
        try:
            documents = json.loads(current_user.documents)
        except:
            pass
            
    return render_template('profile.html', preferences=preferences, settings=settings_data, trips=trips, stats=stats, active_tab='settings', documents=documents)

@user_bp.route('/update-profile', methods=['POST'])
@login_required
def update_profile():
    name = request.form.get('name')
    username = request.form.get('username')
    phone = request.form.get('phone')
    
    current_user.name = name
    current_user.username = username
    current_user.phone = phone
    
    try:
        db.session.commit()
        flash('Profile updated successfully!', 'success')
    except:
        db.session.rollback()
        flash('Error updating profile.', 'error')
        
    return redirect(url_for('user.profile'))

@user_bp.route('/update-preferences', methods=['POST'])
@login_required
def update_preferences():
    travel_types = request.form.getlist('travel_types')
    budget_tier = request.form.get('budget_tier')
    companion_pref = request.form.get('companion_pref')
    
    pref_data = {
        'travel_types': travel_types,
        'budget_tier': budget_tier,
        'companion_pref': companion_pref
    }
    
    current_user.preferences = json.dumps(pref_data)
    
    try:
        db.session.commit()
        flash('Preferences saved!', 'success')
    except:
        db.session.rollback()
        flash('Error saving preferences.', 'error')
        
    return redirect(url_for('user.profile'))

@user_bp.route('/update-settings', methods=['POST'])
@login_required
def update_settings():
    email_notif = request.form.get('email_notif') == 'on'
    location_access = request.form.get('location_access') == 'on'
    sms_notif = request.form.get('sms_notif') == 'on'
    trip_reminders = request.form.get('trip_reminders') == 'on'
    weather_alerts = request.form.get('weather_alerts') == 'on'
    budget_alerts = request.form.get('budget_alerts') == 'on'
    recommendation_alerts = request.form.get('recommendation_alerts') == 'on'
    theme = request.form.get('theme')
    
    settings_data = {
        'email_notif': email_notif,
        'location_access': location_access,
        'sms_notif': sms_notif,
        'trip_reminders': trip_reminders,
        'weather_alerts': weather_alerts,
        'budget_alerts': budget_alerts,
        'recommendation_alerts': recommendation_alerts,
        'theme': theme
    }
    
    current_user.settings = json.dumps(settings_data)
    
    try:
        db.session.commit()
        flash('Notification settings saved successfully!', 'success')
    except:
        db.session.rollback()
        flash('Error saving settings.', 'error')
        
    return redirect(url_for('user.profile', active_tab='settings'))

@user_bp.route('/upload-document/<doc_type>', methods=['POST'])
@login_required
def upload_document(doc_type):
    import os
    from werkzeug.utils import secure_filename
    from datetime import datetime
    from flask import current_app
    
    if doc_type not in ['passport', 'aadhaar', 'visa', 'license']:
        flash("Invalid document type.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    if 'file' not in request.files:
        flash("No file part in request.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    file = request.files['file']
    if file.filename == '':
        flash("No file selected.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    # Validation: supported formats: PDF, JPG, JPEG, PNG
    allowed_exts = {'pdf', 'jpg', 'jpeg', 'png'}
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in allowed_exts:
        flash("Unsupported file format. Only PDF, JPG, JPEG, PNG are allowed.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    # Read file data to check file size limit (5MB)
    file_data = file.read()
    max_size = 5 * 1024 * 1024 # 5MB
    if len(file_data) > max_size:
        flash("File size exceeds the maximum limit of 5MB.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    # Write to a secure destination folder
    upload_dir = os.path.abspath(os.path.join(current_app.root_path, '..', 'uploads'))
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
        
    safe_name = f"user_{current_user.id}_{doc_type}_{secure_filename(file.filename)}"
    filepath = os.path.join(upload_dir, safe_name)
    
    with open(filepath, 'wb') as f:
        f.write(file_data)
        
    docs = {}
    if current_user.documents:
        try:
            docs = json.loads(current_user.documents)
        except:
            pass
            
    docs[doc_type] = {
        'filename': safe_name,
        'original_name': file.filename,
        'upload_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'status': 'Uploaded Successfully',
        'ext': ext
    }
    
    current_user.documents = json.dumps(docs)
    db.session.commit()
    
    flash(f"✔ Uploaded Successfully", "success")
    return redirect(url_for('user.profile', active_tab='documents'))

@user_bp.route('/delete-document/<doc_type>', methods=['POST'])
@login_required
def delete_document(doc_type):
    import os
    from flask import current_app
    
    if doc_type not in ['passport', 'aadhaar', 'visa', 'license']:
        flash("Invalid document type.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    docs = {}
    if current_user.documents:
        try:
            docs = json.loads(current_user.documents)
        except:
            pass
            
    if doc_type in docs:
        filename = docs[doc_type].get('filename')
        try:
            upload_dir = os.path.abspath(os.path.join(current_app.root_path, '..', 'uploads'))
            filepath = os.path.join(upload_dir, filename)
            if os.path.exists(filepath):
                os.remove(filepath)
        except:
            pass
            
        del docs[doc_type]
        current_user.documents = json.dumps(docs)
        db.session.commit()
        flash(f"{doc_type.capitalize()} removed successfully.", "success")
    else:
        flash("Document not found.", "error")
        
    return redirect(url_for('user.profile', active_tab='documents'))

@user_bp.route('/view-document/<doc_type>')
@login_required
def view_document(doc_type):
    import os
    from flask import current_app, send_from_directory, make_response
    
    if doc_type not in ['passport', 'aadhaar', 'visa', 'license']:
        flash("Invalid document type.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    docs = {}
    if current_user.documents:
        try:
            docs = json.loads(current_user.documents)
        except:
            pass
            
    doc_info = docs.get(doc_type)
    if not doc_info:
        flash("Document not found.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    filename = doc_info.get('filename')
    upload_dir = os.path.abspath(os.path.join(current_app.root_path, '..', 'uploads'))
    filepath = os.path.join(upload_dir, filename)
    
    if not os.path.exists(filepath):
        flash("Document file not found on server.", "error")
        return redirect(url_for('user.profile', active_tab='documents'))
        
    # Serve inline to view in browser preview modal / tab
    response = make_response(send_from_directory(upload_dir, filename))
    if doc_info.get('ext') == 'pdf':
        response.headers['Content-Type'] = 'application/pdf'
    elif doc_info.get('ext') in ['jpg', 'jpeg']:
        response.headers['Content-Type'] = 'image/jpeg'
    elif doc_info.get('ext') == 'png':
        response.headers['Content-Type'] = 'image/png'
    response.headers['Content-Disposition'] = 'inline'
    return response
