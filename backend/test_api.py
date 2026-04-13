"""
Test script for API endpoints.
Run this script to test all major API functionalities.
"""

import requests
import json
import sys
from pathlib import Path
import pandas as pd
from io import StringIO

BASE_URL = "http://localhost:8000/api/v1"
TEST_USER = {
    "name": "Test Analyst",
    "email": "test.analyst@example.com",
    "password": "TestPass123!"
}

# Global variable to store auth token
AUTH_TOKEN = None


def print_section(title):
    """Print formatted section title."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def print_success(message):
    """Print success message."""
    print(f"✓ {message}")


def print_error(message):
    """Print error message."""
    print(f"✗ {message}")


def print_info(message):
    """Print info message."""
    print(f"ℹ {message}")


def check_server():
    """Check if server is running."""
    print_section("Checking Server Status")
    
    try:
        response = requests.get("http://localhost:8000/health")
        if response.status_code == 200:
            print_success("Server is running")
            return True
        else:
            print_error(f"Server returned status code: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to server at http://localhost:8000")
        print_info("Make sure to run: python main.py")
        return False


def test_user_registration():
    """Test user registration endpoint."""
    print_section("Testing User Registration")
    
    try:
        response = requests.post(
            f"{BASE_URL}/auth/register",
            json=TEST_USER
        )
        
        if response.status_code == 201:
            print_success("User registered successfully")
            data = response.json()
            print_info(f"User ID: {data['id']}")
            print_info(f"Email: {data['email']}")
            return True
        elif response.status_code == 400:
            print_info("User already exists (this is fine for retesting)")
            return True
        else:
            print_error(f"Registration failed: {response.status_code}")
            print_error(response.text)
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_user_login():
    """Test user login endpoint."""
    global AUTH_TOKEN
    
    print_section("Testing User Login")
    
    try:
        login_data = {
            "email": TEST_USER["email"],
            "password": TEST_USER["password"]
        }
        
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json=login_data
        )
        
        if response.status_code == 200:
            data = response.json()
            AUTH_TOKEN = data["access_token"]
            print_success("User logged in successfully")
            print_info(f"Token: {AUTH_TOKEN[:50]}...")
            return True
        else:
            print_error(f"Login failed: {response.status_code}")
            print_error(response.text)
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_get_current_user():
    """Test getting current user info."""
    print_section("Testing Get Current User")
    
    if not AUTH_TOKEN:
        print_error("Not authenticated. Run login test first.")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {AUTH_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/auth/me",
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Retrieved current user info")
            print_info(f"Name: {data['name']}")
            print_info(f"Email: {data['email']}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_dataset_upload():
    """Test dataset upload endpoint."""
    global DATASET_ID
    
    print_section("Testing Dataset Upload")
    
    if not AUTH_TOKEN:
        print_error("Not authenticated")
        return False
    
    try:
        # Create sample CSV data
        csv_data = """Name,Age,Salary,Department
John Doe,28,50000,Sales
Jane Smith,32,60000,Marketing
Bob Johnson,45,75000,Engineering
Alice Brown,29,52000,Sales
Charlie Davis,38,70000,Engineering"""
        
        # Save to temporary file
        temp_file = "temp_test_data.csv"
        with open(temp_file, "w") as f:
            f.write(csv_data)
        
        try:
            files = {"file": open(temp_file, "rb")}
            headers = {"Authorization": f"Bearer {AUTH_TOKEN}"}
            
            response = requests.post(
                f"{BASE_URL}/datasets/upload",
                headers=headers,
                files=files,
                data={"description": "Test dataset for API testing"}
            )
            
            if response.status_code == 201:
                data = response.json()
                DATASET_ID = data["id"]
                print_success("Dataset uploaded successfully")
                print_info(f"Dataset ID: {data['id']}")
                print_info(f"File: {data['file_name']}")
                print_info(f"Rows: {data['rows']}, Columns: {data['columns']}")
                return True
            else:
                print_error(f"Upload failed: {response.status_code}")
                print_error(response.text)
                return False
        
        finally:
            Path(temp_file).unlink(missing_ok=True)
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_list_datasets():
    """Test listing datasets."""
    print_section("Testing List Datasets")
    
    if not AUTH_TOKEN:
        print_error("Not authenticated")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {AUTH_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/datasets",
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"Retrieved {len(data)} dataset(s)")
            for ds in data:
                print_info(f"  - {ds['file_name']} (ID: {ds['id']}, Size: {ds['rows']}x{ds['columns']})")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_data_summary(dataset_id):
    """Test getting data summary."""
    print_section("Testing Data Summary")
    
    if not AUTH_TOKEN or not dataset_id:
        print_error("Not authenticated or no dataset")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {AUTH_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/analyze/{dataset_id}/summary",
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Retrieved data summary")
            print_info(f"Total Rows: {data['total_rows']}")
            print_info(f"Total Columns: {data['total_columns']}")
            print_info(f"Columns: {', '.join(data['column_names'])}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_missing_values(dataset_id):
    """Test missing values detection."""
    print_section("Testing Missing Values Detection")
    
    if not AUTH_TOKEN or not dataset_id:
        print_error("Not authenticated or no dataset")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {AUTH_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/analyze/{dataset_id}/missing-values",
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Retrieved missing values analysis")
            print_info(f"Total Missing: {data['total_missing']}")
            if data['total_missing'] > 0:
                print_info("Missing by column:")
                for col, count in data['missing_by_column'].items():
                    if count > 0:
                        print_info(f"  - {col}: {count} ({data['missing_percentage'][col]}%)")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_create_visualization(dataset_id):
    """Test creating a visualization."""
    print_section("Testing Visualization Creation")
    
    if not AUTH_TOKEN or not dataset_id:
        print_error("Not authenticated or no dataset")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {AUTH_TOKEN}"}
        params = {
            "x_column": "Department",
            "y_column": "Salary",
            "title": "Average Salary by Department"
        }
        
        response = requests.post(
            f"{BASE_URL}/visualize/{dataset_id}/bar",
            headers=headers,
            params=params
        )
        
        if response.status_code == 201:
            data = response.json()
            print_success("Visualization created successfully")
            print_info(f"Chart Type: {data['chart_type']}")
            print_info(f"Title: {data['chart_title']}")
            print_info(f"File: {data['file_path']}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            print_error(response.text)
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_ai_ask(dataset_id):
    """Test AI assistant."""
    print_section("Testing AI Assistant")
    
    if not AUTH_TOKEN or not dataset_id:
        print_error("Not authenticated or no dataset")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {AUTH_TOKEN}"}
        question_data = {
            "dataset_id": dataset_id,
            "question": "What is the average salary?",
            "use_ai_api": False
        }
        
        response = requests.post(
            f"{BASE_URL}/ai/ask",
            headers=headers,
            json=question_data
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("AI response received")
            print_info(f"Question: {data['question']}")
            print_info(f"Response: {data['response']}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def test_ml_training(dataset_id):
    """Test ML model training."""
    print_section("Testing ML Model Training")
    
    if not AUTH_TOKEN or not dataset_id:
        print_error("Not authenticated or no dataset")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {AUTH_TOKEN}"}
        training_data = {
            "dataset_id": dataset_id,
            "target_column": "Salary",
            "feature_columns": ["Age"],
            "model_type": "linear_regression"
        }
        
        response = requests.post(
            f"{BASE_URL}/predict/train",
            headers=headers,
            json=training_data
        )
        
        if response.status_code == 201:
            data = response.json()
            print_success("Model trained successfully")
            print_info(f"Model ID: {data['model_id']}")
            print_info(f"R² Score: {data['metrics']['r2_test']:.4f}")
            print_info(f"RMSE: {data['metrics']['rmse_test']:.2f}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            print_error(response.text)
            return False
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False


def run_all_tests():
    """Run all tests."""
    print("\n")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║     AI Data Analyst API - Comprehensive Test Suite        ║")
    print("╚════════════════════════════════════════════════════════════╝")
    
    # Variables for test data
    global DATASET_ID
    DATASET_ID = None
    
    tests = [
        ("Server Status", check_server),
        ("User Registration", test_user_registration),
        ("User Login", test_user_login),
        ("Get Current User", test_get_current_user),
        ("Dataset Upload", test_dataset_upload),
        ("List Datasets", test_list_datasets),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print_error(f"Test crashed: {str(e)}")
            results.append((test_name, False))
    
    # Dataset-specific tests
    if DATASET_ID:
        dataset_tests = [
            ("Data Summary", lambda: test_data_summary(DATASET_ID)),
            ("Missing Values", lambda: test_missing_values(DATASET_ID)),
            ("Create Visualization", lambda: test_create_visualization(DATASET_ID)),
            ("AI Assistant", lambda: test_ai_ask(DATASET_ID)),
            ("ML Training", lambda: test_ml_training(DATASET_ID)),
        ]
        
        for test_name, test_func in dataset_tests:
            try:
                success = test_func()
                results.append((test_name, success))
            except Exception as e:
                print_error(f"Test crashed: {str(e)}")
                results.append((test_name, False))
    
    # Print summary
    print_section("Test Results Summary")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print_success("All tests passed!")
        return 0
    else:
        print_error(f"{total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(run_all_tests())
    except KeyboardInterrupt:
        print("\n\nTests cancelled by user")
        sys.exit(1)
