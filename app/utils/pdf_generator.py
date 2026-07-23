from fpdf import FPDF
import logging
import os
import requests
import urllib.parse

logger = logging.getLogger(__name__)

def clean_pdf_text(text):
    if not text:
        return ""
    text = str(text)
    
    # Common replacements for characters outside ISO-8859-1 (Latin-1)
    replacements = {
        '\u20b9': 'Rs. ',  # Indian Rupee symbol
        '\u2013': '-',      # en-dash
        '\u2014': '-',      # em-dash
        '\u2018': "'",      # left single quote
        '\u2019': "'",      # right single quote
        '\u201c': '"',      # left double quote
        '\u201d': '"',      # right double quote
        '\u2022': '-',      # bullet point
        '\xa0': ' ',        # non-breaking space
    }
    for char, repl in replacements.items():
        text = text.replace(char, repl)
        
    # Strictly encode to latin-1 and decode back to handle any remaining symbols gracefully
    return text.encode('latin-1', errors='replace').decode('latin-1')

class TripPDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return  # Cover page does not have header
        
        # Subtle header on later pages
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(100, 116, 139) # Slate 500
        self.cell(0, 8, 'MoodTravel AI - Premium Travel Itinerary', 0, 0, 'L')
        self.cell(0, 8, f'Page {self.page_no()}', 0, 1, 'R')
        self.set_draw_color(226, 232, 240) # Slate 200
        self.line(15, 18, 195, 18)
        self.ln(5)

    def footer(self):
        if self.page_no() == 1:
            return  # Cover page does not have footer
        
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(148, 163, 184) # Slate 400
        self.cell(0, 10, f'MoodTravel AI Plan | Confidential & Customized', 0, 0, 'C')

def create_pdf(trip_data, plan, share_url=None):
    """
    Creates a highly polished travel itinerary PDF document.
    """
    import copy
    plan = copy.deepcopy(plan) if plan else {}
    
    # Legacy Format Converter
    if 'day_wise_itinerary' not in plan:
        new_day_wise = []
        day_keys = [k for k in plan.keys() if k.startswith('day_')]
        if day_keys:
            day_keys.sort(key=lambda x: int(x.split('_')[1]))
            for dk in day_keys:
                day_data = plan[dk]
                day_num = int(dk.split('_')[1])
                schedule = []
                for period in ['morning', 'afternoon', 'evening']:
                    if period in day_data:
                        acts = day_data[period]
                        if isinstance(acts, list):
                            for act in acts:
                                schedule.append({
                                    "time": period.capitalize(),
                                    "attraction_name": act,
                                    "description": f"Activities planned for the {period}."
                                })
                        else:
                            schedule.append({
                                "time": period.capitalize(),
                                "attraction_name": str(acts),
                                "description": f"Activities planned for the {period}."
                            })
                new_day_wise.append({
                    "day_number": day_num,
                    "date": f"Day {day_num}",
                    "schedule": schedule,
                    "travel_transit": {
                        "local_transport_recommendation": "Local transport",
                        "total_distance": "N/A",
                        "total_travel_time": "N/A"
                    }
                })
        plan['day_wise_itinerary'] = new_day_wise
        
    pdf = TripPDF()
    pdf.set_margins(15, 15, 15)
    pdf.add_page()
    
    # ---------------------------------------------
    # PAGE 1: COVER PAGE
    # ---------------------------------------------
    
    # Hero Dark Blue Background
    pdf.set_fill_color(30, 41, 59)  # Slate 800
    pdf.rect(0, 0, 210, 160, 'F')
    
    # Colored accent bar
    pdf.set_fill_color(79, 70, 229)  # Indigo 600
    pdf.rect(0, 160, 210, 8, 'F')
    
    # Cover Text inside Dark Hero
    pdf.set_xy(20, 40)
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_text_color(129, 140, 248) # Indigo 300
    pdf.cell(0, 8, clean_pdf_text("MOODTRAVEL AI PRESENTS"), 0, 1, 'L')
    
    pdf.set_font('Helvetica', 'B', 28)
    pdf.set_text_color(255, 255, 255)
    title_text = f"Exploring {plan.get('destination', trip_data.get('destination_name', 'Destination'))}"
    pdf.multi_cell(0, 12, clean_pdf_text(title_text))
    
    pdf.ln(5)
    pdf.set_font('Helvetica', 'I', 13)
    pdf.set_text_color(203, 213, 225) # Slate 300
    pdf.multi_cell(0, 7, clean_pdf_text(plan.get('overview', 'Your custom-curated travel experience.')))
    
    # Mood Badge
    pdf.set_xy(20, 125)
    pdf.set_fill_color(99, 102, 241) # Indigo 500
    pdf.rect(20, 125, 45, 10, 'F')
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.cell(45, 10, clean_pdf_text(f"  VIBE: {plan.get('mood_badge', trip_data.get('mood', 'Happy')).upper()}"), 0, 1, 'L')
    
    # Metadata Grid in White area (Lower Half)
    pdf.set_xy(20, 180)
    pdf.set_font('Helvetica', 'B', 16)
    pdf.set_text_color(15, 23, 42) # Slate 900
    pdf.cell(0, 8, clean_pdf_text("Trip Summary"), 0, 1)
    
    pdf.set_draw_color(226, 232, 240)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(6)
    
    # Draw nice metadata table
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(100, 116, 139) # Slate 500
    
    metadata = [
        ("Duration:", f"{plan.get('duration_days', trip_data.get('duration', 2))} Days", "Companion:", f"{plan.get('companion', trip_data.get('companion', 'Solo'))}"),
        ("Budget Vibe:", f"Rs. {plan.get('budget', trip_data.get('budget_pref', 'Variable'))}", "Transport:", f"{plan.get('transportation', 'Car/Public')}")
    ]
    
    for row in metadata:
        pdf.set_x(20)
        pdf.set_font('Helvetica', 'B', 10)
        pdf.set_text_color(79, 70, 229)
        pdf.cell(30, 8, clean_pdf_text(row[0]), 0, 0)
        pdf.set_font('Helvetica', '', 10)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(50, 8, clean_pdf_text(row[1]), 0, 0)
        
        pdf.set_font('Helvetica', 'B', 10)
        pdf.set_text_color(79, 70, 229)
        pdf.cell(30, 8, clean_pdf_text(row[2]), 0, 0)
        pdf.set_font('Helvetica', '', 10)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(50, 8, clean_pdf_text(row[3]), 0, 1)
    
    # ---------------------------------------------
    # PAGE 2: WEATHER, SAFETY, CHECKLIST & QR
    # ---------------------------------------------
    pdf.add_page()
    
    # Section: Weather & Safety
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 8, clean_pdf_text("Essential Travel Info"), 0, 1)
    pdf.set_draw_color(226, 232, 240)
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.ln(5)
    
    # Weather Box (Light Indigo background)
    pdf.set_fill_color(240, 244, 255)
    pdf.rect(15, pdf.get_y(), 180, 24, 'F')
    
    pdf.set_x(18)
    pdf.ln(2)
    pdf.set_x(18)
    weather_info = plan.get('weather_info', {})
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(79, 70, 229)
    pdf.cell(0, 5, clean_pdf_text(f"Weather Forecast: {weather_info.get('temperature', 'Pleasant')} - {weather_info.get('condition', 'Clear')}"), 0, 1)
    pdf.set_x(18)
    pdf.set_font('Helvetica', 'I', 9.5)
    pdf.set_text_color(51, 65, 85)
    pdf.cell(0, 5, clean_pdf_text(f"Advice: {weather_info.get('advice', 'Pack comfortably.')}"), 0, 1)
    pdf.ln(6)
    
    # Draw Checklist and QR Code in side-by-side layout
    y_start = pdf.get_y()
    
    # Left Side: Packing Checklist
    pdf.set_xy(15, y_start)
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(90, 6, clean_pdf_text("Packing Checklist"), 0, 1)
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(51, 65, 85)
    
    checklist = plan.get('packing_checklist', ["Comfortable shoes", "Travel documents", "Chargers & power banks"])
    for item in checklist[:6]:
        pdf.set_x(15)
        pdf.cell(90, 5, clean_pdf_text(f"[ ]  {item}"), 0, 1)
        
    # Right Side: Dynamic QR Code Card & Emergency Contacts
    pdf.set_xy(115, y_start)
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(80, 6, clean_pdf_text("Scan & Share Plan"), 0, 1)
    
    qr_img_path = None
    if share_url:
        try:
            qr_api_url = f"https://api.qrserver.com/v1/create-qr-code/?size=150x150&data={urllib.parse.quote(share_url)}"
            response = requests.get(qr_api_url, timeout=5)
            if response.status_code == 200:
                qr_img_path = os.path.join(os.getcwd(), "temp_qr.png")
                with open(qr_img_path, "wb") as f:
                    f.write(response.content)
        except Exception as e:
            logger.error(f"Failed to fetch dynamic QR: {e}")
            
    if qr_img_path and os.path.exists(qr_img_path):
        pdf.image(qr_img_path, x=115, y=pdf.get_y() + 2, w=28, h=28)
        # Remove QR file
        pdf.set_xy(148, pdf.get_y() + 5)
        pdf.set_font('Helvetica', 'I', 8)
        pdf.set_text_color(100, 116, 139)
        pdf.multi_cell(45, 4, clean_pdf_text("Scan this QR code to access your live plan and share it with friends."))
    else:
        # Mock QR placeholder
        pdf.set_draw_color(148, 163, 184)
        pdf.rect(115, pdf.get_y() + 2, 28, 28)
        pdf.set_xy(115, pdf.get_y() + 12)
        pdf.set_font('Helvetica', '', 8)
        pdf.cell(28, 5, clean_pdf_text("[QR CODE]"), 0, 0, 'C')
        pdf.set_xy(148, pdf.get_y() - 10)
        pdf.set_font('Helvetica', 'I', 8)
        pdf.set_text_color(100, 116, 139)
        pdf.multi_cell(45, 4, clean_pdf_text("Scan link matches live share URL for easy mobile browsing."))

    pdf.set_xy(15, y_start + 45)
    
    # Emergency Contacts Grid
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 6, clean_pdf_text("Emergency Contacts"), 0, 1)
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(51, 65, 85)
    
    contacts = plan.get('emergency_contacts', {})
    pdf.cell(90, 5, clean_pdf_text(f"National Emergency: 112"), 0, 0)
    pdf.cell(90, 5, clean_pdf_text(f"Tourist Helpline: {contacts.get('tourist_helpline', '1363')}"), 0, 1)
    pdf.cell(90, 5, clean_pdf_text(f"Police Assistance: {contacts.get('police', '100')}"), 0, 0)
    pdf.cell(90, 5, clean_pdf_text(f"Nearest Care: {contacts.get('local_hospital', 'City Hospital')}"), 0, 1)
    
    pdf.ln(6)
    
    # Safety Precautions
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 6, clean_pdf_text("Safety Precautions"), 0, 1)
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(51, 65, 85)
    for precaution in plan.get('safety_precautions', []):
        pdf.multi_cell(0, 5, clean_pdf_text(f"- {precaution}"))
        
    # ---------------------------------------------
    # PAGE 3: BOOKINGS & BUDGET BREAKDOWN
    # ---------------------------------------------
    show_booking = plan.get('show_booking', True)
    
    pdf.add_page()
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 8, clean_pdf_text("Booking Suggestions & Budget"), 0, 1)
    pdf.set_draw_color(226, 232, 240)
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.ln(5)
    
    if show_booking:
        # Hotel Booking
        hotel = plan.get('hotel_booking', {})
        pdf.set_font('Helvetica', 'B', 11)
        pdf.set_text_color(79, 70, 229)
        pdf.cell(0, 6, clean_pdf_text(f"Suggested Stay: {hotel.get('name', 'Boutique Resort')}"), 0, 1)
        pdf.set_font('Helvetica', '', 9.5)
        pdf.set_text_color(51, 65, 85)
        pdf.multi_cell(0, 5, clean_pdf_text(f"Details: {hotel.get('details', 'Comfortable accommodation')}"))
        pdf.set_font('Helvetica', 'B', 9.5)
        pdf.set_text_color(79, 70, 229)
        pdf.cell(0, 5, clean_pdf_text(f"Book Hotel: {hotel.get('link', 'https://booking.com')}"), 0, 1, '', False, hotel.get('link', ''))
        pdf.ln(4)
        
        # Flight Booking
        flight = plan.get('flight_booking', {})
        pdf.set_font('Helvetica', 'B', 11)
        pdf.set_text_color(79, 70, 229)
        pdf.cell(0, 6, clean_pdf_text(f"Suggested Flight/Travel: {flight.get('suggestion', 'Standard route')}"), 0, 1)
        pdf.set_font('Helvetica', 'B', 9.5)
        pdf.cell(0, 5, clean_pdf_text(f"Book Travel: {flight.get('link', 'https://skyscanner.com')}"), 0, 1, '', False, flight.get('link', ''))
        pdf.ln(6)
    else:
        pdf.set_font('Helvetica', 'I', 10)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(0, 6, clean_pdf_text("Local Getaway Trip: Booking flight & hotel is omitted."), 0, 1)
        pdf.ln(6)
        
    # Budget Breakdown
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 6, clean_pdf_text("Estimated Budget Breakdown"), 0, 1)
    pdf.ln(3)
    
    breakdown = plan.get('budget_breakdown', {})
    
    # Table Header
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_fill_color(241, 245, 249) # Slate 100
    pdf.set_text_color(15, 23, 42)
    pdf.cell(90, 8, clean_pdf_text("Expense Category"), 1, 0, 'L', True)
    pdf.cell(90, 8, clean_pdf_text("Cost Estimate (Rs.)"), 1, 1, 'R', True)
    
    # Table Rows
    pdf.set_font('Helvetica', '', 10)
    categories = [
        ("Transport", breakdown.get('transport', 0)),
        ("Food & Dining", breakdown.get('food', 0)),
        ("Entry Fees & Activities", breakdown.get('entry_fees', 0)),
        ("Hotel Stay", breakdown.get('hotel', 0)),
        ("Miscellaneous", breakdown.get('other', 0)),
    ]
    
    for cat, val in categories:
        pdf.cell(90, 8, clean_pdf_text(f"  {cat}"), 1, 0, 'L')
        pdf.cell(90, 8, clean_pdf_text(f"Rs. {val:,}"), 1, 1, 'R')
        
    # Table Total
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_fill_color(226, 232, 240) # Slate 200
    pdf.cell(90, 8, clean_pdf_text("  Total Plan Cost"), 1, 0, 'L', True)
    pdf.cell(90, 8, clean_pdf_text(f"Rs. {breakdown.get('total', 0):,}"), 1, 1, 'R', True)

    # ---------------------------------------------
    # PAGE 4+: DAY-WISE ITINERARY
    # ---------------------------------------------
    itinerary_days = plan.get('day_wise_itinerary', [])
    for day_plan in itinerary_days:
        pdf.add_page()
        
        pdf.set_font('Helvetica', 'B', 14)
        pdf.set_text_color(255, 255, 255)
        pdf.set_fill_color(79, 70, 229) # Indigo 600
        # Draw dynamic page banner for Day
        pdf.cell(0, 10, clean_pdf_text(f"   DAY {day_plan.get('day_number', 1)}: Schedule"), 0, 1, 'L', True)
        pdf.ln(5)
        
        # Schedule Items
        schedule = day_plan.get('schedule', [])
        for item in schedule:
            # Check if Attraction or Restaurant
            is_restaurant = 'restaurant_name' in item
            title_text = item.get('restaurant_name') if is_restaurant else item.get('attraction_name', 'Sight')
            
            # Print Time & Title
            pdf.set_font('Helvetica', 'B', 10.5)
            pdf.set_text_color(217, 119, 6) # Amber 600
            pdf.cell(45, 6, clean_pdf_text(f"{item.get('time', '09:00 AM')}:"), 0, 0)
            
            pdf.set_text_color(30, 41, 59)
            pdf.cell(0, 6, clean_pdf_text(title_text), 0, 1)
            
            # Print Description
            pdf.set_font('Helvetica', '', 9.5)
            pdf.set_text_color(71, 85, 105) # Slate 600
            pdf.set_x(20)
            pdf.multi_cell(0, 5, clean_pdf_text(item.get('description', '')))
            
            # Extra Metadata
            pdf.set_font('Helvetica', 'I', 8.5)
            pdf.set_text_color(100, 116, 139)
            
            meta_details = []
            if is_restaurant:
                if 'recommendation' in item:
                    meta_details.append(f"Recommend: {item['recommendation']}")
                if 'cost' in item:
                    meta_details.append(f"Cost: {item['cost']}")
            else:
                if 'opening_hours' in item:
                    meta_details.append(f"Hours: {item['opening_hours']}")
                if 'best_time_to_visit' in item:
                    meta_details.append(f"Best Time: {item['best_time_to_visit']}")
                if 'cost' in item:
                    meta_details.append(f"Cost: {item['cost']}")
                    
            if meta_details:
                pdf.set_x(20)
                pdf.cell(0, 5, clean_pdf_text(" | ".join(meta_details)), 0, 1)
                
            # Clickable Map Link
            map_link = item.get('google_maps_link')
            if map_link:
                pdf.set_x(20)
                pdf.set_font('Helvetica', 'B', 8.5)
                pdf.set_text_color(79, 70, 229)
                pdf.cell(0, 5, clean_pdf_text("View Location on Google Maps"), 0, 1, '', False, map_link)
                
            pdf.ln(3)
            
        # Transit footer for the day
        transit = day_plan.get('travel_transit', {})
        if transit:
            pdf.ln(2)
            pdf.set_fill_color(248, 250, 252) # Slate 50
            pdf.rect(15, pdf.get_y(), 180, 14, 'F')
            pdf.set_xy(18, pdf.get_y() + 2)
            pdf.set_font('Helvetica', 'B', 9)
            pdf.set_text_color(51, 65, 85)
            transit_txt = f"Transit: {transit.get('local_transport_recommendation', 'Cab')} | Est. Distance: {transit.get('total_distance', 'N/A')} | Travel Time: {transit.get('total_travel_time', 'N/A')}"
            pdf.cell(0, 10, clean_pdf_text(transit_txt), 0, 1)
            
    # Clean up temp QR file if it was created
    if qr_img_path and os.path.exists(qr_img_path):
        try:
            os.remove(qr_img_path)
        except Exception as remove_err:
            logger.error(f"Error removing temp QR file: {remove_err}")
            
    return pdf
