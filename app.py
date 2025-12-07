from app import create_app, db
from app.models.booking import Booking
from flask import request, jsonify
from flask_cors import CORS  # <-- IMPORTANT: Ajoutez cette importation
from datetime import datetime
import json
import requests
import os
import socket
import uuid
from sqlalchemy import text

# Create the Flask app
app = create_app()

# ========== CONFIGURATION CORS ==========
# Option 1: Autoriser toutes les origines (pour le développement)
CORS(app)

# Option 2: Autoriser seulement certaines origines
# CORS(app, resources={
#     r"/api/*": {
#         "origins": ["http://localhost:3000", "http://localhost:8080", "http://frontend:80"],
#         "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
#         "allow_headers": ["Content-Type", "Authorization", "Accept"],
#         "supports_credentials": True
#     }
# })

# ========== CONFIGURATION ==========
FLIGHT_SERVICE_URL = os.environ.get('FLIGHT_SERVICE_URL', 'http://localhost:8081/api/flights')
PASSENGER_SERVICE_URL = os.environ.get('PASSENGER_SERVICE_URL', 'http://passenger-service:9090')
WEATHER_SERVICE_URL = os.environ.get('WEATHER_SERVICE_URL', 'http://weather-service:8080') 

print("=" * 60)
print("CONFIGURATION LOADED:")
print(f"FLIGHT_SERVICE_URL: {FLIGHT_SERVICE_URL}")
print(f"PASSENGER_SERVICE_URL: {PASSENGER_SERVICE_URL}")
print(f"WEATHER_SERVICE_URL: {WEATHER_SERVICE_URL}")
print("=" * 60)

def call_flight_service(endpoint='', params=None):
    """Call flight service using configured URL"""
    try:
        # Build URL from configured base URL
        base_url = FLIGHT_SERVICE_URL.rstrip('/')
        
        if endpoint:
            url = f"{base_url}/{endpoint.lstrip('/')}"
        else:
            url = base_url
        
        print(f" Calling: {url}")
        
        headers = {'Content-Type': 'application/json'}
        
        # Try to connect with timeout
        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            print(f" Response: {response.status_code}")
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f" Error: {response.status_code} - {response.text[:200]}")
                return []
                
        except requests.exceptions.ConnectionError as e:
            print(f" Connection refused: {url}")
            print(f" Is flight service running?")
            print(f" Test with: curl {url}")
            return []
            
    except Exception as e:
        print(f" Error: {e}")
        return []

def call_weather_service(cities):
    """Call weather service for multiple cities"""
    try:
        url = f"{WEATHER_SERVICE_URL.rstrip('/')}/api/weather/cities"
        
        print(f"🌤️  Calling weather service: {url}")
        print(f"🌆 Cities: {cities}")
        
        headers = {'Content-Type': 'application/json'}
        data = {'cities': cities}
        
        try:
            response = requests.post(url, json=data, headers=headers, timeout=10)
            print(f"🌤️  Weather response: {response.status_code}")
            
            if response.status_code == 200:
                weather_data = response.json()
                print(f"🌤️  Weather data received: {weather_data}")
                return weather_data
            else:
                print(f"❌ Weather service error: {response.status_code} - {response.text[:200]}")
                return None
                
        except requests.exceptions.ConnectionError as e:
            print(f"❌ Weather service connection refused: {url}")
            print(f"🌤️  Is weather service running?")
            return None
            
    except Exception as e:
        print(f"❌ Error calling weather service: {e}")
        return None
    
@app.route('/api/debug/test-weather', methods=['GET'])
def test_weather_service():
    """Test weather service connectivity"""
    try:
        cities = request.args.get('cities', 'Paris,Rabat')
        city_list = [city.strip() for city in cities.split(',')]
        
        weather_data = call_weather_service(city_list)
        
        if weather_data:
            return jsonify({
                'success': True,
                'message': 'Weather service is working!',
                'url': WEATHER_SERVICE_URL,
                'weather_data': weather_data,
                'test_cities': city_list
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Cannot get weather data',
                'url': WEATHER_SERVICE_URL
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': 'Error testing weather service',
            'url': WEATHER_SERVICE_URL,
            'error': str(e)
        }), 500

# ===== HEALTH CHECK =====

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Test database
        db.session.execute(text('SELECT 1'))
        
        # Test flight service with configured URL
        flight_status = 'unknown'
        flight_url_display = FLIGHT_SERVICE_URL
        
        try:
            response = requests.get(FLIGHT_SERVICE_URL, timeout=5)
            if response.status_code == 200:
                flight_status = 'connected'
                flight_count = len(response.json())
                flight_url_display = f"{FLIGHT_SERVICE_URL} ({flight_count} flights)"
            else:
                flight_status = f'error: {response.status_code}'
        except Exception as e:
            flight_status = f'unreachable: {str(e)[:50]}'
        
        # Get container info
        container_info = {
            'hostname': socket.gethostname(),
            'flight_service_url': FLIGHT_SERVICE_URL,
            'environment': os.environ.get('ENVIRONMENT', 'production')
        }
        
        return jsonify({
            'status': 'healthy',
            'service': 'aerosmart-booking',
            'container': container_info,
            'services': {
                'database': 'connected',
                'flight_service': flight_status,
                'flight_service_url_used': FLIGHT_SERVICE_URL
            }
        })
        
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'flight_service_url': FLIGHT_SERVICE_URL
        }), 503

# ===== FLIGHT ENDPOINTS =====

@app.route('/api/flights', methods=['GET'])
def get_all_flights():
    """Get all flights from flight service"""
    flights = call_flight_service()
    
    return jsonify({
        'success': True,
        'flights': flights if flights else [],
        'count': len(flights) if flights else 0,
        'service_url': FLIGHT_SERVICE_URL
    })

@app.route('/api/flights/search', methods=['GET'])
def search_flights():
    """Search for flights with weather information"""
    try:
        from_city = request.args.get('from', '').strip()
        to_city = request.args.get('to', '').strip()
        date = request.args.get('date', '').strip()
        passengers = int(request.args.get('passengers', 1))
        
        print(f"🔍 Search: {from_city} -> {to_city} on {date} for {passengers} passengers")
        print(f"✈️  Using flight service: {FLIGHT_SERVICE_URL}")
        
        # Get all flights
        all_flights = call_flight_service()
        
        if not all_flights:
            return jsonify({
                'success': True,
                'flights': [],
                'count': 0,
                'message': 'No flights available',
                'service_url': FLIGHT_SERVICE_URL
            })
        
        # Get weather for cities (si les deux villes sont spécifiées)
        weather_data_by_city = {}
        if from_city and to_city:
            raw_weather_data = call_weather_service([from_city, to_city])
            
            if raw_weather_data:
                print(f"🌤️ Raw weather data received: {raw_weather_data}")
                
                # Stocker les données météo par ville
                weather_data_by_city[from_city.lower()] = {
                    'condition': raw_weather_data.get('ville_depart', {}).get('description', 'Non disponible'),
                    'temperature': f"{raw_weather_data.get('ville_depart', {}).get('temperature', '--')}°C",
                    'humidity': f"{raw_weather_data.get('ville_depart', {}).get('humidity', '--')}%",
                    'wind_speed': f"{raw_weather_data.get('ville_depart', {}).get('wind_speed', '--')} km/h"
                }
                
                weather_data_by_city[to_city.lower()] = {
                    'condition': raw_weather_data.get('ville_arrivee', {}).get('description', 'Non disponible'),
                    'temperature': f"{raw_weather_data.get('ville_arrivee', {}).get('temperature', '--')}°C",
                    'humidity': f"{raw_weather_data.get('ville_arrivee', {}).get('humidity', '--')}%",
                    'wind_speed': f"{raw_weather_data.get('ville_arrivee', {}).get('wind_speed', '--')} km/h"
                }
        
        # Filter flights
        filtered_flights = []
        for flight in all_flights:
            try:
                # Extract flight information
                departure_city = flight.get('departureAirport', '').lower()
                arrival_city = flight.get('arrivalAirport', '').lower()
                departure_date = flight.get('departureTime', '')
                
                # Vérifier si le vol correspond aux critères de recherche
                matches = True
                
                # Filtre par ville de départ
                if from_city and from_city.lower() not in departure_city:
                    matches = False
                    
                # Filtre par ville d'arrivée
                if to_city and to_city.lower() not in arrival_city:
                    matches = False
                
                # Filtre par date (si spécifiée)
                if date:
                    try:
                        flight_date = departure_date.split('T')[0] if 'T' in departure_date else departure_date.split(' ')[0]
                        if flight_date != date:
                            matches = False
                    except Exception as date_error:
                        print(f"⚠️  Error parsing date: {date_error}")
                
                # Filtre par capacité
                if 'availableSeats' in flight:
                    if flight['availableSeats'] < passengers:
                        matches = False
                
                # Si le vol correspond à tous les critères, l'ajouter
                if matches:
                    # Ajouter les données météo au vol
                    flight['weather'] = {
                        'departure': weather_data_by_city.get(departure_city, {
                            'condition': 'Donnée non disponible',
                            'temperature': '--°C',
                            'humidity': '--%',
                            'wind_speed': '-- km/h'
                        }),
                        'arrival': weather_data_by_city.get(arrival_city, {
                            'condition': 'Donnée non disponible',
                            'temperature': '--°C',
                            'humidity': '--%',
                            'wind_speed': '-- km/h'
                        })
                    }
                    
                    filtered_flights.append(flight)
                    
            except Exception as e:
                print(f"❌ Error processing flight: {e}")
                continue
        
        print(f"✅ Found {len(filtered_flights)} matching flights")
        
        return jsonify({
            'success': True,
            'flights': filtered_flights,  # Chaque vol contient déjà ses données météo
            'count': len(filtered_flights),
            'search_params': {
                'from': from_city,
                'to': to_city,
                'date': date,
                'passengers': passengers
            },
            'service_url': FLIGHT_SERVICE_URL
        })
        
    except Exception as e:
        print(f"❌ Search error: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'service_url': FLIGHT_SERVICE_URL
        }), 500
    
@app.route('/api/flights/<int:flight_id>', methods=['GET'])
def get_flight_details(flight_id):
    """Get flight by ID"""
    flight = call_flight_service(str(flight_id))
    
    if not flight:
        return jsonify({
            'success': False,
            'error': 'Flight not found'
        }), 404
    
    return jsonify({
        'success': True,
        'flight': flight
    })

# ===== ROUTE DE RÉSERVATION DE VOL =====

@app.route('/api/flights/book', methods=['POST', 'OPTIONS'])
def book_flight():
    """Créer une nouvelle réservation de vol"""
    
    # Gestion explicite des requêtes OPTIONS pour CORS
    if request.method == 'OPTIONS':
        # Répondre aux pré-vols CORS
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'POST,OPTIONS')
        return response
    
    try:
        # Récupérer les données de la requête
        data = request.get_json()
        print(f"📥 Données reçues pour réservation: {data}")
        
        if not data:
            return jsonify({
                "success": False,
                "error": "Données de réservation manquantes"
            }), 400
        
        # Valider les données requises
        required_fields = ['flight_id', 'passengers', 'total_price']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    "success": False,
                    "error": f"Champ requis manquant: {field}"
                }), 400
        
        # Vérifier que le vol existe
        flight_id = data['flight_id']
        flight_response = requests.get(f"{FLIGHT_SERVICE_URL}/{flight_id}")
        
        if flight_response.status_code != 200:
            return jsonify({
                "success": False,
                "error": "Vol non trouvé"
            }), 404
        
        flight_data = flight_response.json().get('flight', {})
        
        # Créer un ID de réservation unique
        booking_id = f"BK{str(uuid.uuid4()).replace('-', '').upper()[:8]}"
        
        # Créer l'enregistrement de réservation
        booking = Booking(
            booking_reference=booking_id,
            customer_name=data.get('contact_info', {}).get('full_name', 'Passager'),
            customer_email=data.get('contact_info', {}).get('email', ''),
            customer_phone=data.get('contact_info', {}).get('phone', ''),
            service_type='flight',
            service_details=json.dumps({
                'flight_id': flight_id,
                'flight_details': flight_data,
                'passengers': data['passengers'],
                'baggage_selection': data.get('baggage_selection', {}),
                'class': data.get('class', 'economy'),
                'contact_info': data.get('contact_info', {}),
                'user_id': data.get('user_id')
            }),
            booking_date=datetime.utcnow(),
            number_of_people=len(data['passengers']),
            total_price=data['total_price'],
            user_id=data.get('user_id'),
            status='CONFIRMED'
        )
        
        db.session.add(booking)
        db.session.commit()
        
        # Réponse de succès
        response_data = {
            "success": True,
            "booking_id": booking_id,
            "message": "Réservation confirmée avec succès",
            "flight_id": flight_id,
            "passenger_id": data['passengers'][0].get('passengerId') if data.get('passengers') else None,
            "total_price": data['total_price'],
            "status": "CONFIRMED",
            "booking_date": datetime.utcnow().isoformat(),
            "booking_details": {
                "reference": booking_id,
                "flight": {
                    "from": flight_data.get('departureAirport'),
                    "to": flight_data.get('arrivalAirport'),
                    "departure": flight_data.get('departureTime'),
                    "arrival": flight_data.get('arrivalTime'),
                    "flight_number": flight_data.get('flightNumber')
                },
                "passenger": {
                    "name": data.get('contact_info', {}).get('full_name'),
                    "email": data.get('contact_info', {}).get('email')
                },
                "baggage": data.get('baggage_selection', {})
            }
        }
        
        print(f"✅ Réservation créée: {booking_id}")
        
        return jsonify(response_data), 201
        
    except Exception as e:
        db.session.rollback()
        print(f"❌ Erreur lors de la réservation: {str(e)}")
        return jsonify({
            "success": False,
            "error": f"Erreur lors de la réservation: {str(e)}"
        }), 500

# ===== DEBUG ENDPOINTS =====

@app.route('/api/debug/config', methods=['GET'])
def debug_config():
    """Debug configuration"""
    return jsonify({
        'success': True,
        'configuration': {
            'flight_service_url': FLIGHT_SERVICE_URL,
            'passenger_service_url': PASSENGER_SERVICE_URL,
            'hostname': socket.gethostname(),
            'environment': dict(os.environ)
        }
    })

@app.route('/api/debug/test-flight', methods=['GET'])
def test_flight_service():
    """Test flight service connectivity"""
    try:
        print(f" Testing flight service: {FLIGHT_SERVICE_URL}")
        
        response = requests.get(FLIGHT_SERVICE_URL, timeout=10)
        
        if response.status_code == 200:
            flights = response.json()
            return jsonify({
                'success': True,
                'message': f'Flight service is working! Found {len(flights)} flights',
                'url': FLIGHT_SERVICE_URL,
                'status': response.status_code,
                'flight_count': len(flights)
            })
        else:
            return jsonify({
                'success': False,
                'message': f'Flight service returned {response.status_code}',
                'url': FLIGHT_SERVICE_URL,
                'status': response.status_code,
                'error': response.text[:200] if response.text else 'No response'
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': 'Cannot connect to flight service',
            'url': FLIGHT_SERVICE_URL,
            'error': str(e)
        }), 500

# ===== BOOKING ENDPOINTS =====

@app.route('/api/bookings', methods=['POST'])
def create_booking():
    """Create a booking"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        # Required fields
        required = ['customer_name', 'customer_email', 'flight_id']
        for field in required:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        # Get flight details
        flight = call_flight_service(str(data['flight_id']))
        
        if not flight:
            return jsonify({
                'success': False,
                'error': 'Flight not found'
            }), 404
        
        # Calculate price
        flight_price = float(flight.get('price', 0))
        passengers = data.get('passengers', 1)
        total_price = flight_price * passengers
        
        # Create booking
        booking = Booking(
            customer_name=data['customer_name'],
            customer_email=data['customer_email'],
            customer_phone=data.get('customer_phone', ''),
            service_type='flight',
            service_details=json.dumps({
                'flight': flight,
                'passengers': passengers,
                'user_id': data.get('user_id')
            }),
            booking_date=datetime.utcnow(),
            number_of_people=passengers,
            total_price=total_price,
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
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/bookings', methods=['GET'])
def get_all_bookings():
    """Get all bookings"""
    try:
        bookings = Booking.query.order_by(Booking.created_at.desc()).all()
        
        return jsonify({
            'success': True,
            'bookings': [booking.to_dict() for booking in bookings],
            'count': len(bookings)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
@app.route('/api/admin/pending-passengers', methods=['GET'])
def get_pending_passengers():
    """Get all passengers with pending bookings directly from database"""
    try:
        print("📋 Fetching pending passengers directly from database...")
        
        # Version corrigée avec les bonnes colonnes users
        query = text("""
            SELECT 
                p.passenger_id,
                p.name,
                p.civilite,
                p.email as passenger_email,
                p.telephone,
                p.seat_number,
                p.code_pays,
                p.created_at as passenger_created_at,
                
                b.id as booking_id,
                b.flight_id,
                b.user_id,
                b.seat_number as booking_seat,
                b.baggage_type,
                b.total_price,
                b.status,
                b.created_at as booking_created_at,
                b.updated_at,
                
                u.username,
                u.email as user_email
                
            FROM passengers p
            JOIN bookings b ON p.booking_id = b.id
            LEFT JOIN users u ON b.user_id = u.id
            WHERE b.status = 'PENDING'
            ORDER BY b.created_at DESC
        """)
        
        result = db.session.execute(query)
        
        passengers = []
        for row in result:
            passenger = {
                'passengerId': row.passenger_id,
                'name': row.name,
                'civilite': row.civilite,
                'email': row.passenger_email,  # email du passager
                'telephone': row.telephone or '',
                'seatNumber': row.seat_number or row.booking_seat or '',
                'codePays': row.code_pays or '',
                'passengerCreatedAt': row.passenger_created_at.isoformat() if row.passenger_created_at else None,
                
                'bookingId': row.booking_id,
                'flightId': row.flight_id,
                'userId': row.user_id,
                'baggageType': row.baggage_type or 'STANDARD',
                'totalPrice': float(row.total_price) if row.total_price else 0.0,
                'status': row.status or 'PENDING',
                'bookingCreatedAt': row.booking_created_at.isoformat() if row.booking_created_at else None,
                'bookingUpdatedAt': row.updated_at.isoformat() if row.updated_at else None,
                
                'userInfo': {
                    'username': row.username,
                    'email': row.user_email
                } if row.username else None
            }
            passengers.append(passenger)
        
        print(f"✅ Found {len(passengers)} pending passengers")
        
        return jsonify({
            'success': True,
            'passengers': passengers,
            'count': len(passengers),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        print(f"❌ Error in get_pending_passengers: {e}")
        import traceback
        print(f"📋 Full traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

if __name__ == '__main__':
    print(" AeroSmart Booking Service")
    print("=" * 60)
    print(f" Flight Service URL: {FLIGHT_SERVICE_URL}")
    print(f" Passenger Service URL: {PASSENGER_SERVICE_URL}")
    print(f"  Container: {socket.gethostname()}")
    print("")
    print("Endpoints:")
    print("  GET  /api/health          - Health check")
    print("  GET  /api/debug/config    - Debug configuration")
    print("  GET  /api/debug/test-flight - Test flight service")
    print("  GET  /api/flights         - Get all flights")
    print("  GET  /api/flights/search  - Search flights")
    print("  GET  /api/flights/<id>    - Get flight details")
    print("  GET  /api/bookings        - Get all bookings")
    print("  POST /api/bookings        - Create booking")
    print("  POST /api/flights/book    - Book a flight (NEW)")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)