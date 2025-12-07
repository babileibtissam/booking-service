import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

def test_aiven_connection():
    print("🔍 Testing Aiven MySQL Connection...")
    
    config = {
        'host': os.getenv('DB_HOST'),
        'port': int(os.getenv('DB_PORT', 3306)),
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
        'database': os.getenv('DB_NAME'),
        'ssl_ca': os.getenv('MYSQL_SSL_CA', 'ca.pem'),
        'ssl_verify_cert': True,
        'ssl_verify_identity': True,
        'charset': 'utf8mb4',
        'connect_timeout': 10
    }
    
    print(f"📡 Connecting to: {config['host']}:{config['port']}")
    
    try:
        # Connect with SSL
        connection = pymysql.connect(**config)
        
        # Test query
        with connection.cursor() as cursor:
            cursor.execute('SELECT version()')
            version = cursor.fetchone()
            print(f"✅ MySQL Version: {version[0]}")
            
            # List tables
            cursor.execute('SHOW TABLES')
            tables = cursor.fetchall()
            print(f"📊 Tables in database: {len(tables)}")
            for table in tables[:5]:  # Show first 5 tables
                print(f"   - {table[0]}")
        
        connection.close()
        print("🎉 Connection successful!")
        return True
        
    except pymysql.Error as e:
        print(f"❌ Connection failed with error: {e}")
        
        # Try alternative connection method
        print("\n🔄 Trying alternative connection method...")
        try:
            # Try without SSL verification
            config['ssl_verify_cert'] = False
            config['ssl_verify_identity'] = False
            
            connection = pymysql.connect(**config)
            print("✅ Connection successful with SSL verification disabled!")
            connection.close()
            return True
            
        except pymysql.Error as e2:
            print(f"❌ Alternative also failed: {e2}")
            return False

if __name__ == "__main__":
    test_aiven_connection()