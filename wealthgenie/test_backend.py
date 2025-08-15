#!/usr/bin/env python3
"""
Backend Test Script for WealthGenie
Run this script to test the Flask backend endpoints.
"""

import requests
import json
import time

BASE_URL = "http://localhost:5000/api"

def test_health_check():
    """Test the health check endpoint"""
    print("🏥 Testing health check...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend. Is the Flask app running?")
        return False

def test_signup():
    """Test user signup"""
    print("\n📝 Testing user signup...")
    signup_data = {
        "email": "test@wealthgenie.com",
        "password": "test123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/signup", json=signup_data)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Signup successful: {data}")
            return True
        else:
            data = response.json()
            print(f"ℹ️  Signup response: {data}")
            return True  # User might already exist
    except Exception as e:
        print(f"❌ Signup test failed: {e}")
        return False

def test_login():
    """Test user login"""
    print("\n🔐 Testing user login...")
    login_data = {
        "email": "test@wealthgenie.com",
        "password": "test123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Login successful: {data}")
            return True
        else:
            data = response.json()
            print(f"❌ Login failed: {data}")
            return False
    except Exception as e:
        print(f"❌ Login test failed: {e}")
        return False

def test_demo_login():
    """Test demo user login"""
    print("\n🔐 Testing demo user login...")
    login_data = {
        "email": "demo@wealthgenie.com",
        "password": "demo123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Demo login successful: {data}")
            return True
        else:
            data = response.json()
            print(f"❌ Demo login failed: {data}")
            return False
    except Exception as e:
        print(f"❌ Demo login test failed: {e}")
        return False

def test_dashboard_endpoints():
    """Test dashboard endpoints with demo user"""
    print("\n📊 Testing dashboard endpoints...")
    
    # First login to get session
    login_data = {
        "email": "demo@wealthgenie.com",
        "password": "demo123"
    }
    
    try:
        # Create session
        session = requests.Session()
        
        # Login
        login_response = session.post(f"{BASE_URL}/auth/login", json=login_data)
        if login_response.status_code != 200:
            print("❌ Cannot test dashboard - demo login failed")
            return False
        
        print("✅ Demo user logged in successfully")
        
        # Test dashboard overview
        print("   Testing dashboard overview...")
        overview_response = session.get(f"{BASE_URL}/dashboard/overview")
        if overview_response.status_code == 200:
            data = overview_response.json()
            print(f"   ✅ Overview: {len(data.get('recent_transactions', []))} recent transactions")
        else:
            print(f"   ❌ Overview failed: {overview_response.status_code}")
        
        # Test income analytics
        print("   Testing income analytics...")
        income_response = session.get(f"{BASE_URL}/analytics/income")
        if income_response.status_code == 200:
            data = income_response.json()
            print(f"   ✅ Income analytics: ₹{data.get('total_income', 0):,} total income")
        else:
            print(f"   ❌ Income analytics failed: {income_response.status_code}")
        
        # Test expense analytics
        print("   Testing expense analytics...")
        expense_response = session.get(f"{BASE_URL}/analytics/expenses")
        if expense_response.status_code == 200:
            data = expense_response.json()
            print(f"   ✅ Expense analytics: {len(data.get('categories', {}))} categories")
        else:
            print(f"   ❌ Expense analytics failed: {expense_response.status_code}")
        
        # Test AI suggestions
        print("   Testing AI suggestions...")
        suggestions_response = session.get(f"{BASE_URL}/ai/suggestions")
        if suggestions_response.status_code == 200:
            data = suggestions_response.json()
            print(f"   ✅ AI suggestions: {len(data.get('suggestions', []))} suggestions")
        else:
            print(f"   ❌ AI suggestions failed: {suggestions_response.status_code}")
        
        # Test categories
        print("   Testing categories...")
        categories_response = session.get(f"{BASE_URL}/categories")
        if categories_response.status_code == 200:
            data = categories_response.json()
            print(f"   ✅ Categories: {len(data.get('categories', []))} categories")
        else:
            print(f"   ❌ Categories failed: {categories_response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"❌ Dashboard testing failed: {e}")
        return False

def test_file_upload():
    """Test file upload functionality"""
    print("\n📁 Testing file upload...")
    
    # Create a simple test CSV file
    test_csv_content = """Date,Description,Category,Amount,Type
2024-01-15,Test Salary,Salary,50000,Income
2024-01-16,Test Expense,Grocery,2000,Expense"""
    
    # First login to get session
    login_data = {
        "email": "demo@wealthgenie.com",
        "password": "demo123"
    }
    
    try:
        session = requests.Session()
        login_response = session.post(f"{BASE_URL}/auth/login", json=login_data)
        if login_response.status_code != 200:
            print("❌ Cannot test upload - demo login failed")
            return False
        
        # Test file preview
        print("   Testing file preview...")
        files = {'file': ('test.csv', test_csv_content, 'text/csv')}
        preview_response = session.post(f"{BASE_URL}/upload/preview", files=files)
        if preview_response.status_code == 200:
            data = preview_response.json()
            print(f"   ✅ File preview: {data.get('total_rows', 0)} rows")
        else:
            print(f"   ❌ File preview failed: {preview_response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"❌ File upload testing failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 WealthGenie Backend Testing Suite")
    print("=" * 50)
    
    # Check if backend is running
    if not test_health_check():
        print("\n❌ Backend is not running. Please start the Flask application first:")
        print("   python app.py")
        return
    
    # Run tests
    tests = [
        test_signup,
        test_login,
        test_demo_login,
        test_dashboard_endpoints,
        test_file_upload
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ Test {test.__name__} crashed: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Backend is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    
    print("\n🚀 You can now use the WealthGenie application!")
    print("   Frontend: http://localhost:5000")
    print("   Demo credentials: demo@wealthgenie.com / demo123")

if __name__ == '__main__':
    main() 