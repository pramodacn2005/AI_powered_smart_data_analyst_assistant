#!/usr/bin/env python3
"""
Setup and testing script for AI Powered Data Analyst Backend.
Helps with database initialization and testing the API.
"""

import os
import sys
import mysql.connector
from pathlib import Path
import json

def print_header(text):
    """Print formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")

def create_database():
    """Create MySQL database if it doesn't exist."""
    print_header("Creating MySQL Database")
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        DB_HOST = os.getenv("DATABASE_HOST", "localhost")
        DB_USER = os.getenv("DATABASE_USER", "root")
        DB_PASSWORD = os.getenv("DATABASE_PASSWORD", "password")
        DB_NAME = os.getenv("DATABASE_NAME", "ai_data_analyst")
        
        # Connect to MySQL
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD
        )
        
        cursor = conn.cursor()
        
        # Drop existing database (optional - for testing)
        # cursor.execute(f"DROP DATABASE IF EXISTS {DB_NAME}")
        
        # Create database
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        print(f"✓ Database '{DB_NAME}' created successfully")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"✗ Error creating database: {str(e)}")
        print("Make sure MySQL is running and credentials are correct")
        return False


def setup_environment():
    """Check and setup environment."""
    print_header("Checking Environment")
    
    # Check Python version
    if sys.version_info < (3, 9):
        print(f"✗ Python 3.9+ required (have {sys.version_info.major}.{sys.version_info.minor})")
        return False
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor}")
    
    # Check .env file
    if Path(".env").exists():
        print("✓ .env file found")
    else:
        print("⚠️  .env file not found. Create one with database credentials")
        return False
    
    # Check directories
    for dir_name in ["uploads", "visualizations", "models"]:
        Path(dir_name).mkdir(exist_ok=True)
        print(f"✓ {dir_name}/ directory ready")
    
    return True


def init_database():
    """Initialize database tables."""
    print_header("Initializing Database Tables")
    
    try:
        from database import init_db
        init_db()
        print("✓ Database tables created successfully")
        return True
    except Exception as e:
        print(f"✗ Error initializing database: {str(e)}")
        return False


def test_api_endpoints():
    """Test basic API endpoints."""
    print_header("Testing API Endpoints")
    
    import requests
    import json
    
    BASE_URL = "http://localhost:8000/api/v1"
    
    # Test 1: Health check
    print("Testing: Health Check...")
    try:
        response = requests.get("http://localhost:8000/health")
        if response.status_code == 200:
            print("✓ Server is running")
        else:
            print(f"✗ Server health check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to server. Make sure it's running on http://localhost:8000")
        return False
    
    # Test 2: API status
    print("Testing: API Status...")
    try:
        response = requests.get(f"{BASE_URL}/status")
        if response.status_code == 200:
            print("✓ API is operational")
        else:
            print(f"✗ API status check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        return False
    
    # Test 3: User registration
    print("Testing: User Registration...")
    try:
        test_user = {
            "name": "Test User",
            "email": "test@example.com",
            "password": "TestPass123!"
        }
        
        response = requests.post(f"{BASE_URL}/auth/register", json=test_user)
        if response.status_code == 201:
            print("✓ User registration works")
            return True
        elif response.status_code == 400:
            # User might already exist
            print("✓ User registration endpoint responds correctly")
            return True
        else:
            print(f"✗ Registration failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        return False


def display_startup_info():
    """Display startup information."""
    print_header("Setup Complete!")
    
    print("To start the server, run:")
    print("  python main.py")
    print("\nAPI will be accessible at:")
    print("  - API: http://localhost:8000/api/v1")
    print("  - Documentation: http://localhost:8000/api/docs")
    print("  - ReDoc: http://localhost:8000/api/redoc")
    print("\nDefault test credentials:")
    print("  - Email: test@example.com")
    print("  - Password: TestPass123!")
    print("\nNext steps:")
    print("  1. Start the server: python main.py")
    print("  2. Visit http://localhost:8000/api/docs for Interactive API docs")
    print("  3. Register a new user or login")
    print("  4. Upload your first CSV/Excel file")
    print("  5. Explore the data analysis features")


def main():
    """Run complete setup."""
    print("\n")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║  AI Powered Smart Data Analyst - Backend Setup Script    ║")
    print("╚════════════════════════════════════════════════════════════╝")
    
    steps = [
        ("Environment Setup", setup_environment),
        ("Database Creation", create_database),
        ("Database Initialization", init_database),
    ]
    
    for step_name, step_func in steps:
        if not step_func():
            print(f"\n✗ Setup failed at: {step_name}")
            print("Please fix the issues above and try again")
            sys.exit(1)
    
    print("\n✓ All setup steps completed successfully!")
    
    # Ask if user wants to test API
    # Note: Only works if server is running
    response = input("\nDo you want to test API endpoints? (requires server running) [y/N]: ").strip().lower()
    if response == 'y':
        test_api_endpoints()
    
    display_startup_info()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n✗ Unexpected error: {str(e)}")
        sys.exit(1)
