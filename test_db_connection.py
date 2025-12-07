# test_db_connection.py
import os
from dotenv import load_dotenv
import pymysql
import ssl

# Load environment variables
load_dotenv()

def test_direct_connection():
    """Test direct pymysql connection"""
    print("=" * 60)
    print("🔧 Testing direct database connection with pymysql")
    print("=" * 60)
    
    # Get credentials
    db_host = os.getenv('DB_HOST')
    db_port = int(os.getenv('DB_PORT', '28391'))
    db_user = os.getenv('DB_USER')
    db_password = os.getenv('DB_PASSWORD')
    db_name = os.getenv('DB_NAME')
    ssl_ca = os.getenv('MYSQL_SSL_CA', 'ca.pem')
    
    print(f"Host: {db_host}:{db_port}")
    print(f"Database: {db_name}")
    print(f"User: {db_user}")
    print(f"SSL CA: {ssl_ca}")
    
    # Test multiple connection methods
    connection_methods = [
        {
            'name': 'Without SSL',
            'params': {
                'host': db_host,
                'port': db_port,
                'user': db_user,
                'password': db_password,
                'database': db_name,
                'ssl': None
            }
        },
        {
            'name': 'With SSL (no verification)',
            'params': {
                'host': db_host,
                'port': db_port,
                'user': db_user,
                'password': db_password,
                'database': db_name,
                'ssl': {
                    'ca': ssl_ca,
                    'check_hostname': False,
                    'verify_cert': False
                }
            }
        },
        {
            'name': 'With SSL (minimal)',
            'params': {
                'host': db_host,
                'port': db_port,
                'user': db_user,
                'password': db_password,
                'database': db_name,
                'ssl': {'ca': ssl_ca}
            }
        }
    ]
    
    for method in connection_methods:
        print(f"\n🔍 Testing: {method['name']}")
        try:
            connection = pymysql.connect(**method['params'])
            cursor = connection.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            print(f"✅ SUCCESS! Result: {result}")
            cursor.close()
            connection.close()
            
            # If this works, use these parameters
            print(f"\n🎯 Use these parameters in your Flask app:")
            print(f"   SQLALCHEMY_DATABASE_URI = mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}")
            print(f"   With connect_args: ssl={{'ca': '{ssl_ca}', 'verify_cert': false}}")
            return True
            
        except Exception as e:
            print(f"❌ FAILED: {e}")
    
    print("\n💡 Download a fresh CA certificate from Aiven Console:")
    print("   1. Go to Aiven Console → Your service → Overview")
    print("   2. Click 'Download CA certificate'")
    print("   3. Save as 'ca.pem' in your project root")
    
    return False

if __name__ == '__main__':
    test_direct_connection()