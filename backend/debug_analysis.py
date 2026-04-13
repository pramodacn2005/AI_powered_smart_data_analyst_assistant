#!/usr/bin/env python3
"""
Debug script for the analyze dataset issue
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_analysis():
    """Test the analysis endpoint"""
    print("🔍 Testing analysis endpoint...")

    # First, register a user
    register_data = {
        "name": "Test User",
        "email": "test@example.com",
        "password": "Test@1234"
    }

    register_response = requests.post(f"{BASE_URL}/api/v1/auth/register", json=register_data)
    print(f"Register status: {register_response.status_code}")

    # Then login
    login_data = {
        "email": "test@example.com",
        "password": "Test@1234"
    }

    login_response = requests.post(f"{BASE_URL}/api/v1/auth/login", json=login_data)
    print(f"Login status: {login_response.status_code}")

    if login_response.status_code == 200:
        token = login_response.json().get("access_token")
        headers = {"Authorization": f"Bearer {token}"}

        # Try to get datasets
        datasets_response = requests.get(f"{BASE_URL}/api/v1/datasets", headers=headers)
        print(f"Datasets status: {datasets_response.status_code}")

        if datasets_response.status_code == 200:
            datasets = datasets_response.json()
            print(f"Found {len(datasets)} datasets")

            if len(datasets) > 0:
                dataset_id = datasets[0]["id"]
                print(f"Testing analysis for dataset {dataset_id}")

                # Try analysis
                analysis_response = requests.get(f"{BASE_URL}/api/v1/analyze/{dataset_id}/summary", headers=headers)
                print(f"Analysis status: {analysis_response.status_code}")

                if analysis_response.status_code == 200:
                    data = analysis_response.json()
                    print("✅ Analysis successful!")
                    print(f"Summary keys: {list(data.get('summary', {}).keys())}")
                    print(f"Charts: {len(data.get('charts', []))}")
                    print(f"Insights: {len(data.get('insights', []))}")
                else:
                    print(f"❌ Analysis failed: {analysis_response.text}")
            else:
                print("❌ No datasets found. Please upload a dataset first through the frontend.")
        else:
            print(f"❌ Could not get datasets: {datasets_response.text}")
    else:
        print(f"❌ Login failed: {login_response.text}")

if __name__ == "__main__":
    test_analysis()