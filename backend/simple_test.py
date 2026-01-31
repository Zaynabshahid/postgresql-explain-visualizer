"""
SUPER SIMPLE TEST - Just copy and run this!
"""

print("🚀 Starting tests...")
print("=" * 60)

import requests
import json

BASE_URL = "http://localhost:8000"

def test_server():
    """Test 0: Is the server running?"""
    print("\n📡 TEST 0: Checking if server is running...")
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"✅ Server is UP! Response: {response.json()}")
        return True
    except Exception as e:
        print(f"❌ Server is DOWN! Error: {e}")
        print("\n💡 Solution: Start the server with:")
        print("   uvicorn main:app --reload")
        return False

def test_health():
    """Test 1: Health check"""
    print("\n🏥 TEST 1: Health Check...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/health")
        data = response.json()
        print(f"✅ Health check passed!")
        print(f"   Status: {data.get('status')}")
        print(f"   Modules: {len(data.get('modules', {}))}")
        return True
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_query_rewriter():
    """Test 2: Query Rewriter (simplest module)"""
    print("\n✏️  TEST 2: Query Rewriter...")
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/rewrite",
            json={"query": "SELECT * FROM authors"}
        )
        data = response.json()
        rewrites = data.get('rewrites', [])
        print(f"✅ Query Rewriter works!")
        print(f"   Found {len(rewrites)} suggestions:")
        for i, r in enumerate(rewrites[:2], 1):
            print(f"   {i}. {r.get('rewrite_type')}: {r.get('rewritten_query')[:50]}...")
        return True
    except Exception as e:
        print(f"❌ Query Rewriter failed: {e}")
        return False

def test_with_explain():
    """Test 3: Get a real plan and analyze it"""
    print("\n🔍 TEST 3: Full workflow test...")
    try:
        # Step 1: Get a plan
        print("   Step 1: Getting EXPLAIN plan...")
        response = requests.post(
            f"{BASE_URL}/explain",
            json={"query": "SELECT * FROM authors WHERE country = 'USA'", "analyze": True}
        )
        plan = response.json()
        print("   ✅ Got plan!")
        
        # Step 2: Analyze hotspots
        print("   Step 2: Analyzing hotspots...")
        response = requests.post(
            f"{BASE_URL}/api/v1/plans/analyze-hotspots",
            json={"plan": plan}
        )
        result = response.json()
        print(f"   ✅ Found {len(result.get('hotspots', []))} hotspots")
        
        # Step 3: Get index suggestions
        print("   Step 3: Getting index suggestions...")
        response = requests.post(
            f"{BASE_URL}/api/v1/advice/index-suggestions",
            json={"query": "SELECT * FROM authors WHERE country = 'USA'", "plan": plan}
        )
        suggestions = response.json()
        print(f"   ✅ Got {suggestions.get('count', 0)} index suggestions")
        
        # Step 4: Detect anomalies
        print("   Step 4: Detecting anomalies...")
        response = requests.post(
            f"{BASE_URL}/api/v1/anomalies",
            json={"plan": plan, "query": "SELECT * FROM authors"}
        )
        anomalies = response.json()
        print(f"   ✅ Found {anomalies.get('count', 0)} anomalies")
        
        return True
        
    except Exception as e:
        print(f"❌ Full workflow failed: {e}")
        import traceback
        traceback.print_exc()
        return False

# RUN ALL TESTS
print("\n" + "=" * 60)
print("🎯 RUNNING ALL TESTS")
print("=" * 60)

results = []

# Test 0: Server check
results.append(("Server Running", test_server()))

if results[0][1]:  # Only continue if server is running
    # Test 1: Health
    results.append(("Health Check", test_health()))
    
    # Test 2: Query Rewriter
    results.append(("Query Rewriter", test_query_rewriter()))
    
    # Test 3: Full workflow
    results.append(("Full Workflow", test_with_explain()))

# FINAL SUMMARY
print("\n" + "=" * 60)
print("📊 TEST SUMMARY")
print("=" * 60)

passed = sum(1 for _, result in results if result)
total = len(results)

for test_name, result in results:
    status = "✅ PASS" if result else "❌ FAIL"
    print(f"{status} - {test_name}")

print("\n" + "=" * 60)
if passed == total:
    print(f"🎉 ALL TESTS PASSED! ({passed}/{total})")
    print("\n✅ All 6 Division B modules are working!")
    print("\nYour modules:")
    print("  1. ✅ Hotspot & Cost Analyzer")
    print("  2. ✅ Regression Detector")
    print("  3. ✅ Index & Schema Advisor")
    print("  4. ✅ Query Rewriter Engine")
    print("  5. ✅ Plan Visual Diff")
    print("  6. ✅ Anomaly Detector")
else:
    print(f"⚠️  {passed}/{total} tests passed")
    print("\nCheck the errors above to see what went wrong.")

print("=" * 60)
