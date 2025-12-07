from flask import Blueprint, request, jsonify
from app import db
from app.models.booking import Booking
from datetime import datetime
import json
import requests
import os
from flask_cors import cross_origin

main_routes = Blueprint('main', __name__)

# Configuration - UPDATED PORT TO 8081
FLIGHT_SERVICE_URL = os.environ.get('FLIGHT_SERVICE_URL', 'http://localhost:8081/api/flights')
PASSENGER_SERVICE_URL = os.environ.get('PASSENGER_SERVICE_URL', 'http://localhost:9090')

def call_flight_service(endpoint, method='GET', data=None, params=None):
    """Helper function to make requests to flight service"""
    url = f"{FLIGHT_SERVICE_URL}/{endpoint}".rstrip('/')
    headers = {'Content-Type': 'application/json'}
    
    try:
        if method.upper() == 'GET':
            response = requests.get(url, params=params, headers=headers, timeout=10)
        elif method.upper() == 'POST':
            response = requests.post(url, json=data, headers=headers, timeout=10)
        elif method.upper() == 'PUT':
            response = requests.put(url, json=data, headers=headers, timeout=10)
        elif method.upper() == 'DELETE':
            response = requests.delete(url, headers=headers, timeout=10)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error calling flight service: {str(e)}")
        raise Exception(f"Flight service unavailable: {str(e)}")

def calculate_baggage_price(baggage_selection):
    """Calculate total baggage price"""
    baggage_prices = {
        'hand_baggage': 0,
        'checked_baggage_23kg': 200,
        'checked_baggage_32kg': 350,
        'extra_baggage': 400
    }
    
    total = 0
    for baggage_type, count in baggage_selection.items():
        if count > 0:
            total += baggage_prices.get(baggage_type, 0) * count
    
    return total

# ===== FLIGHT SEARCH & SELECTION =====

@main_routes.route('/api/flights/search', methods=['GET'])
@cross_origin()
def search_flights():
    """Search for flights based on criteria - USING EXTERNAL SERVICE"""
    try:
        departure = request.args.get('from', '')
        arrival = request.args.get('to', '')
        date = request.args.get('date')
        passengers = int(request.args.get('passengers', 1))
        
        if not all([departure, arrival, date]):
            return jsonify({'error': 'Missing required parameters: from, to, date'}), 400
        
        # Call the external flight service
        params = {
            'departure': departure,
            'arrival': arrival,
            'date': date
        }
        
        flights_data = call_flight_service('search', 'GET', params=params)
        
        # Filter flights with available seats
        available_flights = []
        for flight in flights_data:
            # Handle different field names from external service
            capacity = flight.get('capacity', flight.get('availableSeats', passengers))
            available_seats = flight.get('availableSeats', capacity)
            
            if available_seats >= passengers:
                available_flights.append(flight)
        
        return jsonify({
            'success': True,
            'flights': available_flights,
            'search_params': {
                'from': departure,
                'to': arrival,
                'date': date,
                'passengers': passengers
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@main_routes.route('/api/flights/<int:flight_id>', methods=['GET'])
@cross_origin()
def get_flight_details(flight_id):
    """Get detailed information about a specific flight - USING EXTERNAL SERVICE"""
    try:
        # Call the external flight service
        flight_data = call_flight_service(str(flight_id))
        
        # Mapping aéroport -> ville
        airport_to_city = {
            'CMN': 'Casablanca', 'RAK': 'Marrakech', 'AGA': 'Agadir',
            'FEZ': 'Fès', 'TNG': 'Tanger', 'CDG': 'Paris', 
            'ORY': 'Paris', 'MAD': 'Madrid', 'BCN': 'Barcelone'
        }
        
        # Add city information to flight data
        departure_airport = flight_data.get('departureAirport', '')
        arrival_airport = flight_data.get('arrivalAirport', '')
        
        flight_data['departure_city'] = airport_to_city.get(departure_airport, departure_airport)
        flight_data['arrival_city'] = airport_to_city.get(arrival_airport, arrival_airport)
        
        return jsonify({
            'success': True,
            'flight': flight_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@main_routes.route('/api/flights/<int:flight_id>/baggage', methods=['GET'])
@cross_origin()
def get_baggage_options(flight_id):
    """Get baggage options for a flight"""
    try:
        # Verify flight exists in external service
        flight_data = call_flight_service(str(flight_id))
        
        baggage_options = [
            {
                'type': 'hand_baggage',
                'name': 'Bagage à main',
                'weight': '7kg',
                'dimensions': '55x40x20cm',
                'included': True,
                'price': 0
            },
            {
                'type': 'checked_baggage_23kg',
                'name': 'Bagage en soute - 23kg',
                'weight': '23kg',
                'dimensions': '158cm linéaire',
                'included': False,
                'price': 200.00
            },
            {
                'type': 'checked_baggage_32kg',
                'name': 'Bagage en soute - 32kg',
                'weight': '32kg',
                'dimensions': '158cm linéaire',
                'included': False,
                'price': 350.00
            },
            {
                'type': 'extra_baggage',
                'name': 'Bagage supplémentaire',
                'weight': '23kg',
                'dimensions': '158cm linéaire',
                'included': False,
                'price': 400.00
            }
        ]
        
        return jsonify({
            'success': True,
            'baggage_options': baggage_options,
            'flight': flight_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# ===== BOOKING CREATION =====

@main_routes.route('/api/flights/book', methods=['POST'])
@cross_origin()
def create_flight_booking():
    try:
        data = request.get_json()
        
        # Add user_id validation
        required_fields = ['flight_id', 'passengers', 'contact_info', 'baggage_selection', 'user_id']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Get flight data from external service
        flight_data = call_flight_service(str(data['flight_id']))
        
        # Check seat availability
        passengers_count = len(data['passengers'])
        available_seats = flight_data.get('availableSeats', flight_data.get('capacity', passengers_count))
        if available_seats < passengers_count:
            return jsonify({'error': 'Not enough seats available'}), 400
        
        # Calculate total price using price from external service
        flight_price = flight_data.get('price', 0)
        base_price = flight_price * passengers_count
        baggage_price = calculate_baggage_price(data['baggage_selection'])
        total_price = base_price + baggage_price
        
        # Parse departure time from flight data
        departure_time_str = flight_data.get('departureTime')
        if departure_time_str:
            try:
                # Handle different datetime formats from Spring Boot
                if 'T' in departure_time_str:
                    booking_date = datetime.fromisoformat(departure_time_str.replace('Z', '+00:00'))
                else:
                    booking_date = datetime.strptime(departure_time_str, '%Y-%m-%d %H:%M:%S')
            except Exception as time_error:
                print(f"Error parsing departure time: {time_error}")
                booking_date = datetime.utcnow()
        else:
            booking_date = datetime.utcnow()
        
        # Create booking WITH USER ASSOCIATION
        booking = Booking(
            customer_name=data['contact_info']['full_name'],
            customer_email=data['contact_info']['email'],
            customer_phone=data['contact_info']['phone'],
            service_type='flight',
            service_details=json.dumps({
                'flight_details': flight_data,
                'passengers': data['passengers'],
                'baggage_selection': data['baggage_selection'],
                'booking_class': data.get('class', 'economy'),
                'user_id': data['user_id']
            }),
            booking_date=booking_date,
            number_of_people=passengers_count,
            total_price=total_price,
            user_id=data['user_id']
        )
        
        db.session.add(booking)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Flight booking created successfully',
            'booking': booking.to_dict(),
            'booking_reference': booking.booking_reference
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

# ===== CITIES & AIRPORTS =====

@main_routes.route('/api/airports', methods=['GET'])
@cross_origin()
def get_airports():
    """Get list of available airports"""
    airports = [
        {'code': 'CMN', 'name': 'Aéroport Mohammed V', 'city': 'Casablanca', 'country': 'Maroc'},
        {'code': 'RAK', 'name': 'Aéroport Marrakech-Ménara', 'city': 'Marrakech', 'country': 'Maroc'},
        {'code': 'FEZ', 'name': 'Aéroport Fès-Saïss', 'city': 'Fès', 'country': 'Maroc'},
        {'code': 'TNG', 'name': 'Aéroport Tanger-Ibn Battouta', 'city': 'Tanger', 'country': 'Maroc'},
        {'code': 'CDG', 'name': 'Aéroport Charles de Gaulle', 'city': 'Paris', 'country': 'France'},
        {'code': 'ORY', 'name': 'Aéroport Paris-Orly', 'city': 'Paris', 'country': 'France'},
        {'code': 'MAD', 'name': 'Aéroport Madrid-Barajas', 'city': 'Madrid', 'country': 'Espagne'},
        {'code': 'BCN', 'name': 'Aéroport Barcelone-El Prat', 'city': 'Barcelone', 'country': 'Espagne'}
    ]
    
    return jsonify({
        'success': True,
        'airports': airports
    }), 200

# ===== FLIGHT SELECTION WITH PASSENGER =====

@main_routes.route('/api/flights/<int:flight_id>/select', methods=['POST'])
@cross_origin()
def select_flight_with_passenger(flight_id):
    """
    Endpoint appelé lors de la sélection d'un vol
    Utilise le service externe pour les données du vol
    """
    try:
        data = request.get_json()
        print(f"🎯 Received flight selection request for flight {flight_id}: {data}")
        
        # Vérifier que le vol existe via le service externe
        flight_data = call_flight_service(str(flight_id))
        
        # Récupérer les informations du passager depuis la requête
        passenger_data = data.get('passenger', {})
        user_data = data.get('user', {})
        user_email = passenger_data.get('email') or user_data.get('email')
        
        if not user_email:
            return jsonify({'error': 'Missing passenger email'}), 400
        
        # Appeler le service passager pour créer ou récupérer le passager
        try:
            # D'abord, vérifier si le passager existe
            passenger_get_url = f'{PASSENGER_SERVICE_URL}/passenger/email/{user_email}'
            print(f"🔍 Checking existing passenger: {passenger_get_url}")
            
            response = requests.get(passenger_get_url, timeout=5)
            
            if response.status_code == 200:
                passenger = response.json()
                print(f'✅ Passager existant trouvé: {passenger}')
            else:
                # Créer un nouveau passager
                passenger_payload = {
                    'userId': user_data.get('id'),
                    'email': user_email,
                    'name': passenger_data.get('name', user_data.get('username', 'Passager')),
                    'civilite': passenger_data.get('civilite', 'M.'),
                    'telephone': passenger_data.get('telephone', user_data.get('phone', '')),
                    'codePays': passenger_data.get('codePays', '+212'),
                    'seatNumber': passenger_data.get('seatNumber', 'AUTO')
                }
                
                passenger_create_url = f'{PASSENGER_SERVICE_URL}/passenger/create-or-update'
                print(f"📝 Creating new passenger: {passenger_create_url}")
                print(f"📦 Payload: {passenger_payload}")
                
                response = requests.post(
                    passenger_create_url,
                    json=passenger_payload,
                    headers={'Content-Type': 'application/json'},
                    timeout=5
                )
                
                if response.status_code in [200, 201]:
                    passenger = response.json()
                    print(f'✅ Nouveau passager créé: {passenger}')
                else:
                    error_text = response.text
                    print(f'❌ Failed to create passenger: {response.status_code} - {error_text}')
                    raise Exception(f'Failed to create passenger: {response.status_code} - {error_text}')
            
            # Retourner les informations du vol et du passager
            return jsonify({
                'success': True,
                'flight': flight_data,
                'passenger': passenger,
                'user': user_data,
                'message': 'Flight selected and passenger processed successfully'
            }), 200
            
        except requests.exceptions.RequestException as e:
            print(f'⚠️ Erreur lors de l\'appel au service passager: {str(e)}')
            # Même en cas d'erreur, on retourne les infos du vol
            return jsonify({
                'success': True,
                'flight': flight_data,
                'warning': 'Passenger service unavailable, but flight selection successful',
                'message': 'Flight selected successfully'
            }), 200
        
    except Exception as e:
        print(f'💥 Unexpected error in flight selection: {str(e)}')
        return jsonify({'error': str(e)}), 400

# ===== BASIC BOOKING ENDPOINTS =====

@main_routes.route('/api/bookings', methods=['POST'])
@cross_origin()
def create_booking():
    """Create a new booking"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['customer_name', 'customer_email', 'service_type', 'booking_date', 'total_price']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        booking = Booking(
            customer_name=data['customer_name'],
            customer_email=data['customer_email'],
            customer_phone=data.get('customer_phone'),
            service_type=data['service_type'],
            service_details=json.dumps(data.get('service_details', {})),
            booking_date=datetime.fromisoformat(data['booking_date'].replace('Z', '+00:00')),
            number_of_people=data.get('number_of_people', 1),
            total_price=float(data['total_price']),
            user_id=data.get('user_id')
        )
        
        db.session.add(booking)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Booking created successfully',
            'booking': booking.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@main_routes.route('/api/bookings', methods=['GET'])
@cross_origin()
def get_all_bookings():
    """Get all bookings"""
    try:
        bookings = Booking.query.order_by(Booking.created_at.desc()).all()
        
        return jsonify({
            'success': True,
            'bookings': [booking.to_dict() for booking in bookings],
            'count': len(bookings)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@main_routes.route('/api/bookings/<string:booking_reference>', methods=['GET'])
@cross_origin()
def get_booking(booking_reference):
    """Get a specific booking by reference"""
    try:
        booking = Booking.query.filter_by(booking_reference=booking_reference).first()
        if not booking:
            return jsonify({'error': 'Booking not found'}), 404
        
        return jsonify({
            'success': True,
            'booking': booking.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# ===== USER BOOKINGS =====

@main_routes.route('/api/users/<int:user_id>/bookings', methods=['GET'])
@cross_origin()
def get_user_bookings(user_id):
    """Get all bookings for a specific user"""
    try:
        # Filter bookings by user_id
        bookings = Booking.query.filter_by(user_id=user_id).order_by(Booking.created_at.desc()).all()
        
        return jsonify({
            'success': True,
            'bookings': [booking.to_dict() for booking in bookings],
            'count': len(bookings)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

# ===== HEALTH CHECKS =====

@main_routes.route('/api/health', methods=['GET'])
@cross_origin()
def health_check():
    return jsonify({'status': 'healthy', 'message': 'AeroSmart API is running'})

@main_routes.route('/api/flights/health', methods=['GET'])
@cross_origin()
def flight_service_health_check():
    try:
        # Try to call the flight service to check if it's available
        flights = call_flight_service('', 'GET')
        return jsonify({
            'status': 'healthy', 
            'message': 'Flight service is connected',
            'flights_count': len(flights) if isinstance(flights, list) else 'N/A'
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'message': 'Flight service is unavailable',
            'error': str(e)
        }), 503