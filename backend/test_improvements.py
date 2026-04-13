#!/usr/bin/env python3
"""
Test script for the improved AI Data Analyst Assistant
"""

import requests
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def test_health():
    """Test health endpoint"""
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"✅ Health check: {response.status_code}")
        return response.status_code == 200
    except:
        print("❌ Health check failed")
        return False

def test_register():
    """Test user registration"""
    data = {
        "name": "Test User",
        "email": "test@example.com",
        "password": "Test@1234"
    }
    try:
        response = requests.post(f"{BASE_URL}/api/v1/auth/register", json=data)
        print(f"✅ Register: {response.status_code}")
        return response.status_code in [201, 400]  # 400 if user exists
    except:
        print("❌ Register failed")
        return False

def test_login():
    """Test user login"""
    data = {
        "email": "test@example.com",
        "password": "Test@1234"
    }
    try:
        response = requests.post(f"{BASE_URL}/api/v1/auth/login", json=data)
        if response.status_code == 200:
            token = response.json().get("access_token")
            print(f"✅ Login: {response.status_code}")
            return f"Bearer {token}"
        else:
            print(f"❌ Login: {response.status_code}")
            return None
    except:
        print("❌ Login failed")
        return None

def test_static_files():
    """Test static file serving"""
    try:
        response = requests.get(f"{BASE_URL}/static/charts/test.png")
        print(f"✅ Static files: {response.status_code}")
        return True
    except:
        print("❌ Static files failed")
        return False

def main():
    print("🧪 Testing AI Data Analyst Assistant")
    print("=" * 50)

    # Test health
    if not test_health():
        print("❌ Backend not running. Please start the backend first.")
        return

    # Test static files
    test_static_files()

    # Test auth
    token = test_login()
    if not token:
        print("❌ Authentication failed")
        return

    print("✅ All basic tests passed!")
    print("\n📋 Next steps:")
    print("1. Open frontend at http://127.0.0.1:3000")
    print("2. Register/Login with test@example.com")
    print("3. Upload a CSV file")
    print("4. Click 'Analyze Dataset' to see improved UI")
    print("5. Check automatic charts and insights")

if __name__ == "__main__":
    main()