import os
import mysql.connector
from dotenv import load_dotenv

def get_connection():
    load_dotenv()
    
    host = os.getenv('DB_HOST')
    name = os.getenv('DB_NAME')
    user = os.getenv('DB_USER')
    password = os.getenv('DB_PASS')
    port = os.getenv('DB_PORT', '25060')
    charset = os.getenv('DB_CHARSET', 'utf8mb4')
    
    # Ensure database name is exactly 'storyframe' as per requirement
    if name != 'storyframe':
        raise ValueError(f"Database name must be 'storyframe', got '{name}'")

    config = {
        'host': host,
        'user': user,
        'password': password,
        'database': name,
        'port': port,
        'charset': charset,
        'ssl_ca': 'ca-certificate.crt',
        'ssl_verify_cert': True,
        'ssl_verify_identity': True
    }
    
    conn = mysql.connector.connect(**config)
    
    # Double check selected database
    cursor = conn.cursor()
    cursor.execute("SELECT DATABASE()")
    current_db = cursor.fetchone()[0]
    if current_db != 'storyframe':
        conn.close()
        raise ValueError(f"Selected database must be 'storyframe', got '{current_db}'")
    cursor.close()
    
    return conn
