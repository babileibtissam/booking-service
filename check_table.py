# check_table.py
from app import create_app, db
from sqlalchemy import text

def check_flights_table():
    app = create_app()
    
    with app.app_context():
        try:
            print("🔍 Checking database connection...")
            
            # Test connection
            db.session.execute(text('SELECT 1'))
            print("✅ Database connection successful!")
            
            # List all tables
            result = db.session.execute(text("SHOW TABLES"))
            tables = [row[0] for row in result]
            
            print(f"\n📋 Found {len(tables)} tables:")
            for table in tables:
                print(f"   - {table}")
            
            # Check for flights or similar tables
            flight_tables = [t for t in tables if 'flight' in t.lower()]
            booking_tables = [t for t in tables if 'book' in t.lower() or 'reserv' in t.lower()]
            
            if flight_tables:
                print(f"\n🎯 Flight tables found: {', '.join(flight_tables)}")
                
                for table_name in flight_tables:
                    print(f"\n📊 Checking table: {table_name}")
                    
                    # Get table structure
                    try:
                        result = db.session.execute(text(f"DESCRIBE {table_name}"))
                        columns = [(row[0], row[1]) for row in result]
                        print(f"📋 Structure of '{table_name}':")
                        for column_name, column_type in columns:
                            print(f"   - {column_name}: {column_type}")
                    except Exception as e:
                        print(f"⚠️  Could not describe table: {e}")
                    
                    # Count rows
                    try:
                        result = db.session.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                        row_count = result.scalar()
                        print(f"📊 Number of rows: {row_count}")
                        
                        # Show sample data if available
                        if row_count > 0:
                            result = db.session.execute(text(f"SELECT * FROM {table_name} LIMIT 3"))
                            print("📝 Sample data (first 3 rows):")
                            for i, row in enumerate(result):
                                # Convert to dict for better readability
                                row_dict = dict(row._mapping)
                                print(f"   Row {i+1}:")
                                for key, value in list(row_dict.items())[:5]:  # Show first 5 columns
                                    print(f"     {key}: {value}")
                                if len(row_dict) > 5:
                                    print(f"     ... and {len(row_dict) - 5} more columns")
                    except Exception as e:
                        print(f"⚠️  Could not count rows: {e}")
            
            if booking_tables:
                print(f"\n📋 Booking tables found: {', '.join(booking_tables)}")
                
            if not flight_tables and not booking_tables:
                print("\n⚠️  No flight or booking tables found in database")
                
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    check_flights_table()