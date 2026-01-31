#!/usr/bin/env python3
import sys
print("Script is running!", flush=True)
sys.stdout.flush()

try:
    import requests
    print("✅ requests module found", flush=True)
except ImportError:
    print("❌ requests module not found. Install with: pip install requests", flush=True)
    sys.exit(1)

BASE_URL = "http://localhost:8000"

print(f"\n🚀 Testing server at {BASE_URL}", flush=True)
print("=" * 60, flush=True)

try:
    response = requests.get(f"{BASE_URL}/", timeout=5)
    print(f"✅ Server is running! Status: {response.status_code}", flush=True)
    print(f"Response: {response.json()}", flush=True)
except requests.exceptions.ConnectionError:
    print("❌ Cannot connect to server!", flush=True)
    print("\n💡 Start the server first:", flush=True)
    print("   uvicorn main:app --reload", flush=True)
    sys.exit(1)
except Exception as e:
    print(f"❌ Error: {e}", flush=True)
    sys.exit(1)

print("\n✅ SERVER IS WORKING! Now test with Postman for better visualization.", flush=True)
