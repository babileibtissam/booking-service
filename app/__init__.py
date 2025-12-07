from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize extensions
db = SQLAlchemy()
cors = CORS()

def create_app():
    # Create Flask app
    app = Flask(__name__)

    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'default-secret-key')
    
    # Get database credentials
    db_user = os.getenv('DB_USER')
    db_password = os.getenv('DB_PASSWORD')
    db_host = os.getenv('DB_HOST')
    db_port = os.getenv('DB_PORT', '28391')
    db_name = os.getenv('DB_NAME')
    
    print("=" * 60)
    print("🚀 AeroSmart Booking Service - Database Configuration")
    print("=" * 60)
    print(f"📡 Connecting to: {db_host}:{db_port}")
    print(f"🗄️  Database: {db_name}")
    print(f"👤 User: {db_user}")
    
    # USE THE WORKING CONNECTION STRING FROM YOUR TEST
    # Connection without SSL since that's what worked
    db_uri = (
        f"mysql+pymysql://{db_user}:{db_password}"
        f"@{db_host}:{db_port}/{db_name}"
        f"?charset=utf8mb4"
        f"&connect_timeout=10"
    )
    
    print(f"🔗 Connection string: {db_uri.split(':')[0]}://***:***@{db_host}:{db_port}/{db_name}")
    
    app.config['SQLALCHEMY_DATABASE_URI'] = db_uri
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # SQLAlchemy engine options (minimal configuration)
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_recycle': 300,
        'pool_pre_ping': True,
        'pool_size': 5,
        'max_overflow': 10,
        'connect_args': {
            'connect_timeout': 10
        }
    }
    
    # CORS configuration
    app.config['CORS_HEADERS'] = 'Content-Type'
    
    # Initialize extensions with app
    db.init_app(app)
    cors.init_app(app)
    
    # Test database connection on startup
    with app.app_context():
        try:
            from sqlalchemy import text
            
            print("\n🔍 Testing database connection...")
            db.session.execute(text('SELECT 1'))
            print("✅ Database connection test: SUCCESS")
            
            # Test if we can access tables
            try:
                result = db.session.execute(text("SHOW TABLES"))
                tables = [row[0] for row in result]
                print(f"📊 Found {len(tables)} tables in database")
                
                if tables:
                    print("📋 Tables:")
                    for table in tables[:10]:  # Show first 10 tables
                        print(f"   - {table}")
                    if len(tables) > 10:
                        print(f"   ... and {len(tables) - 10} more")
                        
                    # Check if flights table exists
                    if 'flights' in tables or 'flight' in tables:
                        print("\n🎯 Flights table found!")
                        # Check flight data
                        result = db.session.execute(text("SELECT COUNT(*) FROM flights"))
                        flight_count = result.scalar()
                        print(f"📊 Number of flights in database: {flight_count}")
                        
                        if flight_count > 0:
                            result = db.session.execute(text("SELECT id, flight_number, departure_airport, arrival_airport FROM flights LIMIT 3"))
                            print("📝 Sample flight data:")
                            for row in result:
                                print(f"   Flight {row[0]}: {row[1]} ({row[2]} → {row[3]})")
                    else:
                        print("\n⚠️  No flights table found. Checking for other booking-related tables...")
                        booking_tables = [t for t in tables if 'book' in t.lower() or 'reserv' in t.lower()]
                        if booking_tables:
                            print(f"📋 Booking-related tables: {', '.join(booking_tables)}")
                        
            except Exception as table_error:
                print(f"⚠️  Could not list tables: {table_error}")
            
            print("=" * 60)
            
        except Exception as e:
            print(f"\n❌ Database connection test failed: {e}")
            print(f"\n💡 Troubleshooting steps:")
            print("1. Check if database credentials are correct")
            print("2. Verify the database is running and accessible")
            print("3. Check network connectivity")
            print("4. Try connecting with direct pymysql as shown in test_db_connection.py")
            print("=" * 60)
    
    return app