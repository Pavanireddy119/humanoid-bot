"""
Test Script for Humanoid Engagement Bot
Run this to test all API endpoints
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"
TEST_USER_ID = "test_user_12345"

# Colors for output
GREEN = '\033[92m'
RED = '\033[91m'
BLUE = '\033[94m'
END = '\033[0m'


def print_header(title):
    print(f"\n{BLUE}{'='*50}")
    print(f"{title}")
    print(f"{'='*50}{END}\n")


def print_success(message):
    print(f"{GREEN}✓ {message}{END}")


def print_error(message):
    print(f"{RED}✗ {message}{END}")


def test_health():
    """Test health endpoint"""
    print_header("Testing Health Check")
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print_success("Health check passed")
            print(json.dumps(response.json(), indent=2))
            return True
        else:
            print_error(f"Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Connection error: {e}")
        return False


def test_chat():
    """Test chat endpoint"""
    print_header("Testing Chat API")
    
    try:
        payload = {
            "user_id": TEST_USER_ID,
            "message": "I need investment options"
        }
        
        response = requests.post(
            f"{BASE_URL}/chat",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Chat request successful")
            print(f"Bot Response: {data.get('response', 'N/A')}")
            return True
        else:
            print_error(f"Chat failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_behavior_tracking():
    """Test behavior tracking"""
    print_header("Testing Behavior Tracking")
    
    try:
        # Test scroll tracking
        payload = {
            "user_id": TEST_USER_ID,
            "event_type": "scroll",
            "data": {"scroll_depth": 45.5}
        }
        
        response = requests.post(
            f"{BASE_URL}/track-behavior",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            print_success("Behavior tracking successful")
            print(json.dumps(response.json(), indent=2))
            return True
        else:
            print_error(f"Behavior tracking failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_inactivity_check():
    """Test inactivity detection"""
    print_header("Testing Inactivity Check")
    
    try:
        response = requests.post(
            f"{BASE_URL}/check-inactivity?user_id={TEST_USER_ID}"
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Inactivity check completed")
            print(f"Should Engage: {data.get('status')}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_lead_capture():
    """Test lead capture"""
    print_header("Testing Lead Capture")
    
    try:
        payload = {
            "email": "test@example.com",
            "name": "Test User",
            "phone": "+91 98765 43210",
            "interest": "Investment Plans",
            "message": "Interested in high yield investments"
        }
        
        response = requests.post(
            f"{BASE_URL}/save-lead",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Lead captured successfully")
            print(f"Lead ID: {data.get('lead_id')}")
            return True
        else:
            print_error(f"Lead capture failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_get_leads():
    """Test getting all leads"""
    print_header("Testing Get Leads")
    
    try:
        response = requests.get(f"{BASE_URL}/leads")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Retrieved leads")
            print(f"Total Leads: {data.get('total_leads')}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_recommendations():
    """Test recommendations"""
    print_header("Testing Recommendations")
    
    try:
        response = requests.post(
            f"{BASE_URL}/recommendations?user_id={TEST_USER_ID}&query=I need an investment plan"
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Recommendations retrieved")
            count = len(data.get('recommendations', []))
            print(f"Recommendations Count: {count}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_session():
    """Test session summary"""
    print_header("Testing Session Summary")
    
    try:
        response = requests.get(f"{BASE_URL}/session/{TEST_USER_ID}")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Session summary retrieved")
            print(f"User ID: {data.get('user_id')}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_statistics():
    """Test admin statistics"""
    print_header("Testing Admin Statistics")
    
    try:
        response = requests.get(f"{BASE_URL}/admin/statistics")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Statistics retrieved")
            print(f"Total Conversations: {data.get('total_conversations')}")
            print(f"Total Leads: {data.get('total_leads')}")
            print(f"Total Users: {data.get('total_users')}")
            print(f"Active Sessions: {data.get('active_sessions')}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_chat_history():
    """Test chat history retrieval"""
    print_header("Testing Chat History")
    
    try:
        response = requests.get(f"{BASE_URL}/chat/history/{TEST_USER_ID}")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Chat history retrieved")
            print(f"Total Messages: {data.get('total_messages')}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def run_all_tests():
    """Run all tests"""
    print(f"\n{BLUE}🤖 HUMANOID ENGAGEMENT BOT - API TEST SUITE{END}")
    print(f"Testing: {BASE_URL}\n")
    
    tests = [
        ("Health Check", test_health),
        ("Chat API", test_chat),
        ("Behavior Tracking", test_behavior_tracking),
        ("Inactivity Check", test_inactivity_check),
        ("Lead Capture", test_lead_capture),
        ("Get Leads", test_get_leads),
        ("Recommendations", test_recommendations),
        ("Session", test_session),
        ("Statistics", test_statistics),
        ("Chat History", test_chat_history),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
            time.sleep(0.5)  # Small delay between tests
        except Exception as e:
            print_error(f"Test {test_name} failed with error: {e}")
            results.append((test_name, False))
    
    # Summary
    print_header("Test Summary")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = f"{GREEN}PASS{END}" if result else f"{RED}FAIL{END}"
        print(f"{status} - {test_name}")
    
    print(f"\n{BLUE}Results: {passed}/{total} tests passed{END}")
    
    if passed == total:
        print(f"{GREEN}🎉 All tests passed! Bot is working correctly.{END}\n")
    else:
        print(f"{RED}⚠️  Some tests failed. Check your setup.{END}\n")


if __name__ == "__main__":
    try:
        run_all_tests()
    except KeyboardInterrupt:
        print(f"\n{RED}Tests interrupted by user{END}\n")
    except Exception as e:
        print_error(f"Unexpected error: {e}")
