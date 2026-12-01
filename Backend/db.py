import os
import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

def initialize_database():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS admins (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS watchlist (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            ticker VARCHAR(30) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_watchlist (user_id, ticker)
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS sip_plans (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NULL,
            monthly_investment DECIMAL(15,2),
            annual_return DECIMAL(8,4),
            years INT,
            total_investment DECIMAL(15,2),
            estimated_returns DECIMAL(15,2),
            future_value DECIMAL(15,2),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        cursor.execute('SELECT id FROM admins LIMIT 1')

        if cursor.fetchone() is None:
            from werkzeug.security import generate_password_hash

            admin_name = os.getenv('ADMIN_NAME')
            admin_email = os.getenv('ADMIN_EMAIL')
            admin_password = os.getenv('ADMIN_PASSWORD')

            if admin_name and admin_email and admin_password:
                cursor.execute(
                    'INSERT INTO admins (name,email,password) VALUES (%s,%s,%s)',
                    (
                        admin_name,
                        admin_email,
                        generate_password_hash(admin_password)
                    )
                )
            else:
                print('Admin not created: Set ADMIN_NAME, ADMIN_EMAIL and ADMIN_PASSWORD.')
        connection.commit()
    except Error as exc:
        print(f'Database initialization warning: {exc}')
    finally:
        if cursor: cursor.close()
        if connection and connection.is_connected(): connection.close()
