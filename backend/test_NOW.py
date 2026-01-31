#!/usr/bin/env python3
"""
SIMPLEST TEST - This WILL show output!
"""

print("="*60)
print("🚀 TESTING STARTED")
print("="*60)

# Test 1: Can we import requests?
print("\n1️⃣  Testing imports...")
try:
    import requests
    print("   ✅ requests module loaded")
except:
    print("   ❌ requests not installed")
    print("   Run: pip install requests")
    exit(1)

# Test 2: Can we connect to server?
print("\n2️⃣  Testing server connection...")
try:
    r = requests.get("http://localhost:8000/", timeout=3)
    print(f"   ✅ Server responded with status {r.status_code}")
except requests.exceptions.ConnectionError:
    print("   ❌ Server not running!")
    print("   Start with: uvicorn main:app --reload")
    exit(1)
except Exception as e:
    print(f"   ❌ Error: {e}")
    exit(1)

# Test 3: Health check
print("\n3️⃣  Testing health endpoint...")
try:
    r = requests.get("http://localhost:8000/api/v1/health", timeout=3)
    if r.status_code == 200:
        print("   ✅ Health check passed!")
        data = r.json()
        print(f"   📊 Status: {data.get('status')}")
        print(f"   📊 Modules loaded: {len(data.get('modules', {}))}")
    else:
        print(f"   ❌ Got status {r.status_code}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 4: Query Rewriter (easiest module)
print("\n4️⃣  Testing Query Rewriter...")
try:
    r = requests.post(
        "http://localhost:8000/api/v1/rewrite",
        json={"query": "SELECT * FROM authors"},
        timeout=3
    )
    if r.status_code == 200:
        data = r.json()
        count = len(data.get('rewrites', []))
        print(f"   ✅ Query Rewriter works! Got {count} suggestions")
    else:
        print(f"   ❌ Got status {r.status_code}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Final result
print("\n" + "="*60)
print("✅ BASIC TESTS COMPLETE!")
print("="*60)
print("\n💡 Next: Test in Postman or use curl commands")
print("="*60)
