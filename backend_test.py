import requests
import sys
import json
from datetime import datetime

class ExoticMicrogreensAPITester:
    def __init__(self, base_url="https://sproutly.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.token = None
        self.admin_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_user_email = f"test_user_{datetime.now().strftime('%H%M%S')}@test.com"
        self.admin_email = "admin@exoticmicrogreens.com"
        self.admin_password = "admin123"

    def run_test(self, name, method, endpoint, expected_status, data=None, use_admin=False):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        # Use admin token if specified and available
        if use_admin and self.admin_token:
            headers['Authorization'] = f'Bearer {self.admin_token}'
        elif self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, list):
                        print(f"   Response: List with {len(response_data)} items")
                    elif isinstance(response_data, dict):
                        if 'access_token' in response_data:
                            print(f"   Response: Authentication successful")
                        elif 'message' in response_data:
                            print(f"   Response: {response_data['message']}")
                        else:
                            print(f"   Response: Dict with {len(response_data)} keys")
                except:
                    print(f"   Response: {response.text[:100]}...")
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")

            return success, response.json() if response.text else {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_user_registration(self):
        """Test user registration"""
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data={
                "email": self.test_user_email,
                "password": "TestPass123!",
                "role": "member"
            }
        )
        if success and 'access_token' in response:
            self.token = response['access_token']
            return True
        return False

    def test_admin_login(self):
        """Test admin login"""
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data={
                "email": self.admin_email,
                "password": self.admin_password
            }
        )
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            return True
        return False

    def test_user_login(self):
        """Test user login with registered credentials"""
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data={
                "email": self.test_user_email,
                "password": "TestPass123!"
            }
        )
        if success and 'access_token' in response:
            self.token = response['access_token']
            return True
        return False

    def test_get_current_user(self):
        """Test getting current user info"""
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200
        )
        return success

    def test_get_microgreens(self):
        """Test getting all microgreens"""
        success, response = self.run_test(
            "Get All Microgreens",
            "GET",
            "microgreens",
            200
        )
        if success:
            print(f"   Found {len(response)} microgreens")
            return len(response) > 0, response
        return False, []

    def test_search_microgreens(self):
        """Test searching microgreens"""
        success, response = self.run_test(
            "Search Microgreens (broccoli)",
            "GET",
            "microgreens?search=broccoli",
            200
        )
        if success:
            print(f"   Search returned {len(response)} results")
        return success

    def test_filter_by_nutrient(self):
        """Test filtering by nutrient"""
        success, response = self.run_test(
            "Filter by Vitamin C",
            "GET",
            "microgreens?nutrient=Vitamin C",
            200
        )
        if success:
            print(f"   Filter returned {len(response)} results")
        return success

    def test_filter_by_use_case(self):
        """Test filtering by use case"""
        success, response = self.run_test(
            "Filter by smoothies",
            "GET",
            "microgreens?use_case=smoothies",
            200
        )
        if success:
            print(f"   Filter returned {len(response)} results")
        return success

    def test_get_single_microgreen(self, microgreen_id):
        """Test getting a single microgreen"""
        success, response = self.run_test(
            "Get Single Microgreen",
            "GET",
            f"microgreens/{microgreen_id}",
            200
        )
        if success:
            print(f"   Retrieved: {response.get('common_name', 'Unknown')}")
        return success

    def test_seed_data(self):
        """Test seeding microgreens data (admin only)"""
        success, response = self.run_test(
            "Seed Microgreens Data",
            "POST",
            "admin/seed-data",
            200,
            use_admin=True
        )
        return success

    def test_invalid_login(self):
        """Test login with invalid credentials"""
        success, response = self.run_test(
            "Invalid Login",
            "POST",
            "auth/login",
            401,
            data={
                "email": "invalid@test.com",
                "password": "wrongpassword"
            }
        )
        return success

    def test_unauthorized_admin_access(self):
        """Test accessing admin endpoint without admin role"""
        success, response = self.run_test(
            "Unauthorized Admin Access",
            "POST",
            "admin/seed-data",
            403,
            use_admin=False  # Use regular user token
        )
        return success

def main():
    print("🧪 Starting Exotic Microgreens API Tests")
    print("=" * 50)
    
    tester = ExoticMicrogreensAPITester()
    
    # Test sequence
    print("\n📝 Phase 1: Authentication Tests")
    
    # Test user registration
    if not tester.test_user_registration():
        print("❌ User registration failed, stopping tests")
        return 1
    
    # Test user login
    if not tester.test_user_login():
        print("❌ User login failed, stopping tests")
        return 1
    
    # Test getting current user
    if not tester.test_get_current_user():
        print("❌ Get current user failed")
    
    # Test admin login
    if not tester.test_admin_login():
        print("❌ Admin login failed, some admin tests will be skipped")
    
    # Test invalid login
    tester.test_invalid_login()
    
    print("\n🌱 Phase 2: Microgreens API Tests")
    
    # Test seeding data first (if admin login worked)
    if tester.admin_token:
        tester.test_seed_data()
    
    # Test getting microgreens
    has_microgreens, microgreens_data = tester.test_get_microgreens()
    
    if has_microgreens and microgreens_data:
        # Test getting a single microgreen
        first_microgreen_id = microgreens_data[0]['id']
        tester.test_get_single_microgreen(first_microgreen_id)
    
    # Test search and filtering
    tester.test_search_microgreens()
    tester.test_filter_by_nutrient()
    tester.test_filter_by_use_case()
    
    print("\n🔒 Phase 3: Authorization Tests")
    
    # Test unauthorized admin access
    tester.test_unauthorized_admin_access()
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed! Backend API is working correctly.")
        return 0
    else:
        failed_tests = tester.tests_run - tester.tests_passed
        print(f"⚠️  {failed_tests} test(s) failed. Please check the backend implementation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())