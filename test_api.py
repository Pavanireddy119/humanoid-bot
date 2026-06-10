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
            "session_id": TEST_USER_ID,
            "message": "I need investment options"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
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
            "session_id": TEST_USER_ID,
            "page": "home",
            "event_type": "scroll",
            "element": "home_page",
            "scroll_depth": 45.5,
            "time_spent": 15,
            "metadata": {"source": "test_script"}
        }
        
        response = requests.post(
            f"{BASE_URL}/api/track",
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
        payload = {
            "session_id": TEST_USER_ID,
            "page": "home",
            "page_category": "home",
            "time_spent": 0,
            "scroll_depth": 0,
            "repeated_page_visits": 1,
            "form_abandoned": False,
            "exit_intent": False,
            "recent_events": []
        }
        response = requests.post(
            f"{BASE_URL}/api/popup-trigger",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Inactivity check completed")
            print(f"Response: {json.dumps(data, indent=2)}")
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
            "session_id": TEST_USER_ID,
            "name": "Test User",
            "email": "test@example.com",
            "phone": "+91 98765 43210",
            "interested_product": "Investment Plans"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/leads",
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


def test_admin_analytics():
    """Test admin analytics"""
    print_header("Testing Admin Analytics")
    
    try:
        response = requests.get(f"{BASE_URL}/api/admin/analytics")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Admin analytics retrieved")
            print(f"Events Returned: {len(data.get('events', []))}")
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
        payload = {
            "session_id": TEST_USER_ID,
            "intent": "investment",
            "page": "investments"
        }
        response = requests.post(
            f"{BASE_URL}/api/recommendations",
            json=payload,
            headers={"Content-Type": "application/json"}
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


def test_session_history():
    """Test session chat history"""
    print_header("Testing Session Chat History")
    
    try:
        response = requests.get(f"{BASE_URL}/api/chats/{TEST_USER_ID}")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Session chat history retrieved")
            print(f"Total Messages: {len(data)}")
            return True
        else:
            print_error(f"Failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_statistics():
    """Test admin chat summary"""
    print_header("Testing Admin Statistics")
    
    try:
        response = requests.get(f"{BASE_URL}/api/admin/chats")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Admin chats retrieved")
            print(f"Total Records: {len(data)}")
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
        response = requests.get(f"{BASE_URL}/api/chats/{TEST_USER_ID}")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Chat history retrieved")
            print(f"Total Messages: {len(data.get('messages', []))}")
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
        ("Admin Analytics", test_admin_analytics),
        ("Recommendations", test_recommendations),
        ("Session History", test_session_history),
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
