# check_flight_data_simple.py
from app import create_app, db
from sqlalchemy import text

def check_flight_data():
    app = create_app()
    
    with app.app_context():
        try:
            print("🔍 Checking flight data (from, to, date)...")
            
            # Test connection
            db.session.execute(text('SELECT 1'))
            print("✅ Database connection successful!\n")
            
            # Get all tables
            result = db.session.execute(text("SHOW TABLES"))
            tables = [row[0] for row in result]
            
            # Find flight tables
            flight_tables = []
            for table in tables:
                lower_name = table.lower()
                if any(keyword in lower_name for keyword in ['flight', 'vol']):
                    flight_tables.append(table)
            
            if not flight_tables:
                print("❌ No flight tables found!")
                return
            
            print(f"📋 Found flight tables: {', '.join(flight_tables)}\n")
            
            for table_name in flight_tables:
                print(f"📊 Table: {table_name}")
                print("-" * 60)
                
                # Get all column names
                result = db.session.execute(text(f"DESCRIBE {table_name}"))
                columns = [row[0] for row in result]
                
                # Find columns that might be from, to, date
                from_cols = [col for col in columns if any(keyword in col.lower() for keyword in 
                         ['from', 'departure', 'origine', 'source', 'origin', 'depart'])]
                
                to_cols = [col for col in columns if any(keyword in col.lower() for keyword in 
                       ['to', 'arrival', 'destination', 'arrivee', 'dest'])]
                
                date_cols = [col for col in columns if any(keyword in col.lower() for keyword in 
                         ['date', 'time', 'datetime', 'departuretime', 'arrivaltime'])]
                
                print(f"📍 From columns: {', '.join(from_cols)}")
                print(f"📍 To columns: {', '.join(to_cols)}")
                print(f"📅 Date columns: {', '.join(date_cols)}\n")
                
                # Try to query with different column combinations
                possible_from = from_cols[0] if from_cols else None
                possible_to = to_cols[0] if to_cols else None
                possible_date = date_cols[0] if date_cols else None
                
                if possible_from and possible_to:
                    # Try to get data
                    try:
                        # Build SELECT query
                        select_cols = []
                        if possible_from:
                            select_cols.append(possible_from)
                        if possible_to:
                            select_cols.append(possible_to)
                        if possible_date:
                            select_cols.append(possible_date)
                        
                        select_query = f"SELECT {', '.join(select_cols)} FROM {table_name}"
                        
                        print(f"📝 Query: {select_query}")
                        
                        result = db.session.execute(text(select_query))
                        
                        # Count total rows
                        count_result = db.session.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                        total_rows = count_result.scalar()
                        
                        print(f"📊 Total flights: {total_rows}\n")
                        
                        if total_rows > 0:
                            print("✈️ FLIGHT DATA:")
                            print("-" * 80)
                            
                            # Show header
                            header = []
                            if possible_from:
                                header.append(f"FROM ({possible_from})")
                            if possible_to:
                                header.append(f"TO ({possible_to})")
                            if possible_date:
                                header.append(f"DATE ({possible_date})")
                            
                            print(" | ".join([f"{col:30}" for col in header]))
                            print("-" * 80)
                            
                            # Show data (limit to 20 rows)
                            limited_query = f"{select_query} LIMIT 20"
                            result = db.session.execute(text(limited_query))
                            
                            for i, row in enumerate(result):
                                values = []
                                row_dict = dict(row._mapping)
                                
                                for col in select_cols:
                                    value = row_dict.get(col)
                                    if value:
                                        # Format value
                                        if isinstance(value, str):
                                            if len(value) > 28:
                                                values.append(f"{value[:25]}...")
                                            else:
                                                values.append(f"{value:28}")
                                        else:
                                            values.append(f"{str(value):28}")
                                    else:
                                        values.append("NULL".center(28))
                                
                                print(f"{i+1:3} | {' | '.join(values)}")
                            
                            if total_rows > 20:
                                print(f"... and {total_rows - 20} more flights")
                            
                            print("-" * 80)
                            
                            # Show some statistics
                            print(f"\n📈 FLIGHT STATISTICS:")
                            
                            # Count unique destinations
                            if possible_from:
                                unique_from = db.session.execute(text(
                                    f"SELECT COUNT(DISTINCT {possible_from}) FROM {table_name}"
                                )).scalar()
                                print(f"📍 Unique departure cities: {unique_from}")
                            
                            if possible_to:
                                unique_to = db.session.execute(text(
                                    f"SELECT COUNT(DISTINCT {possible_to}) FROM {table_name}"
                                )).scalar()
                                print(f"📍 Unique arrival cities: {unique_to}")
                            
                            # Most popular routes
                            if possible_from and possible_to:
                                print(f"\n🎯 Most popular routes:")
                                route_query = f"""
                                    SELECT {possible_from}, {possible_to}, COUNT(*) as flights
                                    FROM {table_name}
                                    GROUP BY {possible_from}, {possible_to}
                                    ORDER BY flights DESC
                                    LIMIT 5
                                """
                                route_result = db.session.execute(text(route_query))
                                
                                for i, row in enumerate(route_result):
                                    from_city, to_city, count = row
                                    print(f"  {i+1}. {from_city} → {to_city}: {count} flights")
                            
                            if possible_date:
                                # Date range
                                date_range = db.session.execute(text(
                                    f"SELECT MIN({possible_date}), MAX({possible_date}) FROM {table_name}"
                                )).fetchone()
                                if date_range[0] and date_range[1]:
                                    print(f"\n📅 Date range: {date_range[0]} to {date_range[1]}")
                    
                    except Exception as e:
                        print(f"⚠️  Error querying table: {e}")
                
                else:
                    print("⚠️  Could not find from/to columns")
                    
                print("\n")
                
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()

def find_flight_columns():
    """Another approach: look for specific column patterns"""
    app = create_app()
    
    with app.app_context():
        try:
            print("🔍 Searching for flight data columns...\n")
            
            result = db.session.execute(text("SHOW TABLES"))
            tables = [row[0] for row in result]
            
            for table_name in tables:
                # Get column details
                result = db.session.execute(text(f"DESCRIBE {table_name}"))
                columns = []
                for row in result:
                    columns.append({
                        'name': row[0],
                        'type': row[1]
                    })
                
                # Check if this looks like a flight table
                column_names = [col['name'].lower() for col in columns]
                
                # Keywords that indicate a flight table
                flight_keywords = ['departure', 'arrival', 'airport', 'flight', 'gate', 'seat']
                matches = sum(1 for col in column_names if any(keyword in col for keyword in flight_keywords))
                
                if matches >= 2:  # At least 2 flight-related columns
                    print(f"✈️  Table '{table_name}' appears to contain flight data")
                    
                    # Show relevant columns
                    relevant_cols = []
                    for col in columns:
                        col_lower = col['name'].lower()
                        if any(keyword in col_lower for keyword in ['from', 'to', 'departure', 'arrival', 'airport', 'date', 'time']):
                            relevant_cols.append(col)
                    
                    if relevant_cols:
                        print("   Relevant columns:")
                        for col in relevant_cols:
                            print(f"   - {col['name']} ({col['type']})")
                    
                    # Try to show some data
                    try:
                        # Build a query with relevant columns
                        select_cols = []
                        for col in relevant_cols[:5]:  # First 5 relevant columns
                            select_cols.append(col['name'])
                        
                        if select_cols:
                            query = f"SELECT {', '.join(select_cols)} FROM {table_name} LIMIT 5"
                            result = db.session.execute(text(query))
                            
                            print("\n   Sample data:")
                            for row in result:
                                row_data = dict(row._mapping)
                                formatted = []
                                for key, value in row_data.items():
                                    if value:
                                        val_str = str(value)
                                        if len(val_str) > 20:
                                            val_str = val_str[:17] + "..."
                                        formatted.append(f"{key}: {val_str}")
                                
                                if formatted:
                                    print(f"   - {' | '.join(formatted)}")
                    except Exception as e:
                        print(f"   ⚠️  Could not fetch data: {e}")
                    
                    print()
            
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == '__main__':
    check_flight_data()
    print("\n" + "="*80 + "\n")
    find_flight_columns()